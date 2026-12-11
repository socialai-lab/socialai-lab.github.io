-- Run against disposable local PostgreSQL after bootstrap_test.sql + setup.sql.
\set ON_ERROR_STOP on
insert into auth.users select ('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid from generate_series(1,17)i;
insert into lab.admins values('00000000-0000-0000-0000-000000000001');
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.social_lab('admin_settings','{"recruitment":true,"discussion":true}');
select public.social_lab('admin_batch','{"study":"hybrid","agent":1}');
select public.social_lab('admin_batch','{"study":"language","agent":1}');
do $$ declare rr record; i int:=2; j int; u uuid; z jsonb; m0 uuid; m1 uuid; m2 uuid; mid bigint; denied boolean; begin
 for rr in select * from lab.rooms where study='hybrid' order by id loop
  for j in 1..4 loop
   u:=('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid;i:=i+1; perform set_config('request.jwt.claim.sub',u::text,true);
   perform public.social_lab('enroll','{"adult":true,"consent":true}');
   perform public.social_lab('join',jsonb_build_object('code',rr.code,'study','hybrid','consent',true));
  end loop;
  for u in select uid from lab.members where room=rr.id loop perform set_config('request.jwt.claim.sub',u::text,true);perform public.social_lab('decision',jsonb_build_object('room',rr.id,'phase','baseline','choice','A','confidence',55)); end loop;
  for u in select uid from lab.members where room=rr.id loop perform set_config('request.jwt.claim.sub',u::text,true);z:=public.social_lab('state',jsonb_build_object('room',rr.id));if z->>'phase'<>'first' then raise exception 'phase error';end if;perform public.social_lab('ack',jsonb_build_object('room',rr.id));perform public.social_lab('decision',jsonb_build_object('room',rr.id,'phase','first','choice','B','confidence',70)); end loop;
  select uid into m0 from lab.members where room=rr.id and slot=0;select uid into m1 from lab.members where room=rr.id and slot=1;select uid into m2 from lab.members where room=rr.id and slot=2;
  perform set_config('request.jwt.claim.sub',m0::text,true);perform public.social_lab('message',jsonb_build_object('room',rr.id,'body','I favor Plan B.'));select id into mid from lab.messages where room=rr.id;
  perform set_config('request.jwt.claim.sub',m1::text,true);z:=public.social_lab('state',jsonb_build_object('room',rr.id));if jsonb_array_length(z->'messages')<>1 then raise exception 'neighbor cannot see message';end if;perform public.social_lab('receipts',jsonb_build_object('room',rr.id,'ids',jsonb_build_array(mid)));
  perform set_config('request.jwt.claim.sub',m2::text,true);z:=public.social_lab('state',jsonb_build_object('room',rr.id));if rr.topology='chain' and jsonb_array_length(z->'messages')<>0 then raise exception 'chain leak';end if;
  perform public.social_lab('receipts',jsonb_build_object('room',rr.id,'ids',jsonb_build_array(mid)));if rr.topology='chain' and exists(select 1 from lab.receipts where message=mid and uid=m2) then raise exception 'forged receipt';end if;
  update lab.rooms set started=clock_timestamp()-interval '100 seconds' where id=rr.id;
  for u in select uid from lab.members where room=rr.id loop perform set_config('request.jwt.claim.sub',u::text,true);perform public.social_lab('decision',jsonb_build_object('room',rr.id,'phase','final','choice','B','confidence',80)); end loop;
  for u in select uid from lab.members where room=rr.id loop perform set_config('request.jwt.claim.sub',u::text,true);perform public.social_lab('optional',jsonb_build_object('room',rr.id,'submit',false)); end loop;
  if (select phase from lab.rooms where id=rr.id)<>'done' then raise exception 'completion error';end if;
 end loop;
 denied:=false;begin perform public.social_lab('admin_status');exception when others then denied:=true;end;if not denied then raise exception 'admin leak';end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
select public.social_lab('post','{"domain":"Research","title":"Synthetic QA","body":"Synthetic text"}');
do $$begin if jsonb_array_length(public.social_lab('feed','{"kind":"post"}'))<>0 then raise exception 'pending post leak';end if;end$$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.social_lab('admin_review',jsonb_build_object('kind','post','id',(select id from lab.posts limit 1),'status','approved'));
set role anon;
select set_config('request.jwt.claim.sub','',false);
do $$begin if jsonb_array_length(public.social_lab('feed','{"kind":"post"}'))<>1 then raise exception 'public feed unavailable';end if; if has_schema_privilege('anon','lab','USAGE') then raise exception 'private schema leak';end if;end$$;
reset role;
select 'Cloud SQL integration checks passed' result;
