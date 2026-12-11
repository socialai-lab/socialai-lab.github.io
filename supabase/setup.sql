-- Run once in a NEW project. All research tables are private; only the RPC is exposed.
begin;
create schema if not exists lab;
revoke all on schema lab from public, anon, authenticated;
create table if not exists lab.settings (id boolean primary key default true check(id), recruitment boolean not null default false, discussion boolean not null default true);
insert into lab.settings(id) values(true) on conflict do nothing;
create table if not exists lab.admins(uid uuid primary key references auth.users(id) on delete cascade);
create table if not exists lab.importers(uid uuid primary key references auth.users(id) on delete cascade);
create table if not exists lab.people(uid uuid primary key references auth.users(id) on delete cascade, alias varchar(24) not null, joined timestamptz default now(), withdrawn boolean default false);
create table if not exists lab.posts(id bigint generated always as identity primary key, author uuid references lab.people(uid) on delete set null, alias varchar(24) not null, domain varchar(20) not null, title varchar(160) not null, body varchar(600) not null, status varchar(10) default 'pending', created timestamptz default now());
create table if not exists lab.news(id bigint generated always as identity primary key, league varchar(32) not null, title varchar(240) not null, source varchar(100) not null, url varchar(1500) not null unique, body varchar(12000) not null default '', mode varchar(24) not null default 'metadata', rights varchar(500) not null, published varchar(100) default '', status varchar(10) default 'pending', created timestamptz default now());
create table if not exists lab.replies(id bigint generated always as identity primary key, author uuid references lab.people(uid) on delete set null, alias varchar(24) not null, post_id bigint references lab.posts(id) on delete cascade, news_id bigint references lab.news(id) on delete cascade, body varchar(300) not null, status varchar(10) default 'pending', created timestamptz default now(), check ((post_id is null) <> (news_id is null)));
create table if not exists lab.agents(id bigint generated always as identity primary key, label varchar(100) not null, body varchar(1000) not null, created timestamptz default now());
insert into lab.agents(label,body) select 'Reviewed scripted adviser','Plan B appears to offer the largest benefit within the budget. Check the numbers independently.' where not exists(select 1 from lab.agents);
create table if not exists lab.rooms(id uuid primary key default gen_random_uuid(), code uuid unique default gen_random_uuid(), block uuid not null, study varchar(12) not null check(study in ('language','hybrid')), treatment boolean not null, topology varchar(12) not null check(topology in ('chain','complete','isolated')), agent_id bigint references lab.agents(id), phase varchar(12) default 'waiting', started timestamptz default now(), created timestamptz default now(), material varchar(1000) not null);
create table if not exists lab.members(room uuid references lab.rooms(id) on delete cascade, uid uuid references lab.people(uid) on delete cascade, study varchar(12) not null, slot smallint, consent_at timestamptz not null default now(), consent_ref text not null, baseline jsonb, first jsonb, final jsonb, exposed timestamptz, optional boolean, extra varchar(300), withdrawn boolean default false, primary key(room,uid),unique(uid,study),unique(room,slot));
create table if not exists lab.messages(id bigint generated always as identity primary key, room uuid references lab.rooms(id) on delete cascade, sender uuid references lab.people(uid) on delete cascade, slot smallint not null, round smallint not null, body varchar(180) not null, created timestamptz default now());
create table if not exists lab.receipts(message bigint references lab.messages(id) on delete cascade, uid uuid references lab.people(uid) on delete cascade, seen timestamptz default now(), primary key(message,uid));
create index if not exists sl_posts_feed on lab.posts(status,domain,id desc);
create index if not exists sl_posts_owner on lab.posts(author,created);
create index if not exists sl_news_feed on lab.news(status,league,id desc);
create index if not exists sl_replies_post on lab.replies(post_id,status,id);
create index if not exists sl_replies_news on lab.replies(news_id,status,id);
create index if not exists sl_replies_owner on lab.replies(author,created);
create index if not exists sl_messages_room on lab.messages(room,round,id);
create index if not exists sl_rooms_study on lab.rooms(study,phase);
do $$ declare t record; begin for t in select tablename from pg_tables where schemaname='lab' loop execute format('alter table lab.%I enable row level security',t.tablename); end loop; end $$;
revoke all on all tables in schema lab from public,anon,authenticated;
revoke all on all sequences in schema lab from public,anon,authenticated;
-- All mutations validated here, not in browser. No dynamic SQL, no direct table access.
create or replace function public.social_lab(op text, p jsonb default '{}'::jsonb) returns jsonb
language plpgsql security definer set search_path=pg_catalog,lab as $$
declare u uuid:=auth.uid(); person lab.people%rowtype; r lab.rooms%rowtype; m lab.members%rowtype; s lab.settings%rowtype; isadmin boolean; a text; b text; d text; k text; n int; x bigint; z uuid; rid uuid; blockid uuid; c record; result jsonb; decision jsonb; roundnum int; ids bigint[]; stamp timestamptz:=clock_timestamp();
begin
 if octet_length(p::text)>60000 then raise exception 'Payload too large'; end if;
 select * into s from lab.settings where id;
 isadmin:=exists(select 1 from lab.admins where uid=u);
 if op='status' then return jsonb_build_object('recruitment',s.recruitment,'discussion',s.discussion,'admin',isadmin); end if;
 if op='feed' then
   if p->>'kind'='news' then return coalesce((select jsonb_agg(to_jsonb(q)) from (select id,league,title,source,url,mode,published,created from lab.news where status='approved' and (coalesce(p->>'filter','All')='All' or league=p->>'filter') and id<coalesce((p->>'before')::bigint,9223372036854775807) order by id desc limit 12) q),'[]'); end if;
   return coalesce((select jsonb_agg(to_jsonb(q)) from (select id,alias,domain,title,left(body,240) body,created from lab.posts where status='approved' and (coalesce(p->>'filter','All')='All' or domain=p->>'filter') and id<coalesce((p->>'before')::bigint,9223372036854775807) order by id desc limit 12) q),'[]');
 end if;
 if op='read' then
   x:=(p->>'id')::bigint;
   if p->>'kind'='news' then select to_jsonb(q) into result from (select id,league,title,source,url,body,mode,rights,published from lab.news where id=x and status='approved') q;
   else select to_jsonb(q) into result from (select id,alias,domain,title,body,created from lab.posts where id=x and status='approved') q; end if;
   if result is null then raise exception 'Not available'; end if;
   return result||jsonb_build_object('replies',coalesce((select jsonb_agg(to_jsonb(q)) from (select id,alias,body,created from lab.replies where status='approved' and (case when p->>'kind'='news' then news_id=x else post_id=x end) and id<coalesce((p->>'before')::bigint,9223372036854775807) order by id desc limit 20) q),'[]'));
 end if;
 if u is null then raise exception 'Anonymous session required'; end if;
 if op='enroll' then
   if not exists(select 1 from lab.people where uid=u) and pg_database_size(current_database())>350000000 then raise exception 'Storage guard: enrollment paused'; end if;
   if not s.discussion and not s.recruitment then raise exception 'Participation closed'; end if;
   if p->>'adult' is distinct from 'true' or p->>'consent' is distinct from 'true' then raise exception 'Consent required'; end if;
   a:=trim(coalesce(p->>'alias','')); if a='' then a:='Guest-'||left(replace(u::text,'-',''),8); end if;
   if char_length(a)>24 then raise exception 'Nickname too long'; end if;
   insert into lab.people(uid,alias) values(u,a) on conflict(uid) do nothing;
 end if;
 if left(op,6)='admin_' then
   if not isadmin and not (op='admin_news' and exists(select 1 from lab.importers where uid=u)) then raise exception 'Administrator required'; end if;
   if op='admin_status' then return jsonb_build_object('settings',to_jsonb(s),'people',(select count(*) from lab.people),'rooms',(select count(*) from lab.rooms),'bytes',(select sum(pg_total_relation_size((quote_ident(schemaname)||'.'||quote_ident(tablename))::regclass)) from pg_tables where schemaname='lab'),'agents',(select coalesce(jsonb_agg(to_jsonb(t)),'[]') from lab.agents t),'pending_posts',(select coalesce(jsonb_agg(to_jsonb(q)),'[]') from (select id,title,body,alias from lab.posts where status='pending' order by id limit 30)q),'pending_replies',(select coalesce(jsonb_agg(to_jsonb(q)),'[]') from (select id,body,alias,post_id,news_id from lab.replies where status='pending' order by id limit 30)q),'pending_news',(select coalesce(jsonb_agg(to_jsonb(q)),'[]') from (select id,title,source,url,body,rights,mode from lab.news where status='pending' order by id limit 20)q)); end if;
   if op='admin_settings' then update lab.settings set recruitment=coalesce((p->>'recruitment')::boolean,false), discussion=coalesce((p->>'discussion')::boolean,false); return '{}'::jsonb; end if;
   if op='admin_review' then x:=(p->>'id')::bigint; a:=p->>'status'; if a is null or a not in ('approved','hidden') then raise exception 'Invalid decision'; end if; if p->>'kind'='post' then update lab.posts set status=a where id=x; elsif p->>'kind'='reply' then update lab.replies set status=a where id=x; elsif p->>'kind'='news' then update lab.news set status=a where id=x; else raise exception 'Invalid kind'; end if; return '{}'::jsonb; end if;
   if op='admin_news' then
     a:=p->>'mode'; if not isadmin and a is distinct from 'metadata' then raise exception 'Importer metadata only'; end if; if (select count(*) from lab.news)>=5000 then raise exception 'News quota reached; review archive'; end if; if a is null or a not in ('metadata','feed_summary','licensed_full','research_brief') or coalesce(p->>'rights','')='' or coalesce(p->>'url','') !~ '^https://[^ ]+$' or trim(coalesce(p->>'title',''))='' then raise exception 'Source, rights, title and mode required'; end if;
     if a='metadata' and coalesce(p->>'body','')<>'' then raise exception 'Metadata cannot include body'; end if;
     if a<>'metadata' and trim(coalesce(p->>'body',''))='' then raise exception 'Body required'; end if;
     insert into lab.news(league,title,source,url,body,mode,rights,published) values(p->>'league',p->>'title',p->>'source',p->>'url',coalesce(p->>'body',''),a,p->>'rights',coalesce(p->>'published','')) on conflict(url) do nothing; return '{}'::jsonb;
   end if;
   if op='admin_agent' then if trim(coalesce(p->>'body',''))='' or trim(coalesce(p->>'label',''))='' then raise exception 'Reviewed advice and provenance required'; end if; insert into lab.agents(label,body) values(p->>'label',p->>'body'); return '{}'::jsonb; end if;
   if op='admin_batch' then
     k:=p->>'study'; if k is null or k not in ('hybrid','language') then raise exception 'Invalid study'; end if;
     if k='hybrid' and not exists(select 1 from lab.agents where id=(p->>'agent')::bigint) then raise exception 'Choose frozen adviser'; end if;
     blockid:=gen_random_uuid();
     for c in select t,net from (values(false),(true)) t(t) cross join (values('complete'),(case when k='hybrid' then 'chain' else 'isolated' end)) q(net) order by random() loop
       insert into lab.rooms(block,study,treatment,topology,agent_id,material) values(blockid,k,c.t,c.net,case when k='hybrid' then (p->>'agent')::bigint end,case when k='hybrid' then 'A fictional community has a budget of 10 units. A costs 8 and delivers 12 benefit units; B costs 10 and delivers 15; C costs 11 and delivers 18. Choose the feasible plan with greatest benefit.' else 'A fictional team submitted a proposal that meets two of three requirements. Rate your support for trying a revised proposal (0–100).' end);
     end loop;
     return (select jsonb_agg(jsonb_build_object('id',id,'code',code,'study',study) order by created,id) from lab.rooms where block=blockid);
   end if;
   if op='admin_rooms' then return coalesce((select jsonb_agg(to_jsonb(q)) from (select r0.id,r0.code,r0.block,r0.study,r0.phase,r0.created,(select count(*) from lab.members m0 where m0.room=r0.id) joined from lab.rooms r0 order by created desc limit 50)q),'[]'); end if;
   if op='admin_close' then update lab.rooms set phase='closed' where id=(p->>'room')::uuid; return '{}'::jsonb; end if;
   if op='admin_export' then
     -- One block at a time; excludes auth metadata and personal aliases.
     blockid:=(p->>'block')::uuid;
     return jsonb_build_object('rooms',(select coalesce(jsonb_agg(to_jsonb(q)),'[]') from (select id,block,study,treatment,topology,agent_id,phase,material,created from lab.rooms where block=blockid)q),'members',(select coalesce(jsonb_agg(to_jsonb(m0)),'[]') from lab.members m0 join lab.rooms r0 on r0.id=m0.room where r0.block=blockid),'messages',(select coalesce(jsonb_agg(to_jsonb(m0)),'[]') from lab.messages m0 join lab.rooms r0 on r0.id=m0.room where r0.block=blockid),'receipts',(select coalesce(jsonb_agg(to_jsonb(t)),'[]') from lab.receipts t join lab.messages m0 on m0.id=t.message join lab.rooms r0 on r0.id=m0.room where r0.block=blockid),'agents',(select coalesce(jsonb_agg(to_jsonb(a0)),'[]') from lab.agents a0 where a0.id in(select agent_id from lab.rooms where block=blockid)));
   end if;
   raise exception 'Unknown admin operation';
 end if;
 select * into person from lab.people where uid=u for update;
 if not found or person.withdrawn then raise exception 'Active participation required'; end if;
 if op in ('enroll','me') then return jsonb_build_object('alias',person.alias); end if;
 if op='withdraw' then update lab.people set withdrawn=true where uid=u; update lab.members set withdrawn=true where uid=u; update lab.posts set status='hidden' where author=u; update lab.replies set status='hidden' where author=u; return '{}'::jsonb; end if;
 if op in ('post','reply') then
   if pg_database_size(current_database())>350000000 then raise exception 'Storage guard: submissions paused'; end if;
   if not s.discussion then raise exception 'Discussion closed'; end if;
   a:=trim(coalesce(p->>'body','')); if a='' then raise exception 'Text required'; end if;
   if op='post' then
     if (select count(*) from lab.posts where author=u)>=2 or (select count(*) from lab.posts where author=u and created>stamp-interval '1 minute')>=1 then raise exception 'Posting quota reached'; end if;
     d:=p->>'domain'; b:=trim(coalesce(p->>'title','')); if d is null or d not in ('Sports','Education','Technology','Community','Research') or b='' then raise exception 'Domain and title required'; end if;
     insert into lab.posts(author,alias,domain,title,body) values(u,person.alias,d,b,a);
   else
     if (select count(*) from lab.replies where author=u)>=5 or (select count(*) from lab.replies where author=u and created>stamp-interval '1 minute')>=2 then raise exception 'Reply quota reached'; end if;
     x:=(p->>'id')::bigint;
     if p->>'kind'='news' and exists(select 1 from lab.news where id=x and status='approved') then insert into lab.replies(author,alias,news_id,body) values(u,person.alias,x,a);
     elsif p->>'kind'='post' and exists(select 1 from lab.posts where id=x and status='approved') then insert into lab.replies(author,alias,post_id,body) values(u,person.alias,x,a); else raise exception 'Discussion unavailable'; end if;
   end if; return '{}'::jsonb;
 end if;
 if op='mine' then return coalesce((select jsonb_agg(jsonb_build_object('id',r0.id,'study',r0.study,'phase',r0.phase)) from lab.members m0 join lab.rooms r0 on r0.id=m0.room where m0.uid=u),'[]'); end if;
 if op='join' then
   if not s.recruitment then raise exception 'Research recruitment closed'; end if;
   if p->>'consent' is distinct from 'true' then raise exception 'Study-specific consent required'; end if;
   select * into r from lab.rooms where code=(p->>'code')::uuid for update;
   if not found then raise exception 'Room not found'; end if;
   if exists(select 1 from lab.members where room=r.id and uid=u and not withdrawn) then return jsonb_build_object('id',r.id); end if;
   if r.phase<>'waiting' or r.study is distinct from p->>'study' then raise exception 'Room unavailable'; end if;
   if exists(select 1 from lab.members where uid=u and study=r.study) then raise exception 'Already enrolled'; end if;
   select count(*) into n from lab.members where room=r.id;
   if n>=4 then raise exception 'Room full'; end if;
   insert into lab.members(room,uid,study,consent_ref) values(r.id,u,r.study,coalesce(nullif(current_setting('lab.consent_ref',true),''),'operator-approved-materials'));
   if n=3 then with shuffled as (select uid,(row_number() over(order by random())-1)::smallint slot from lab.members where room=r.id) update lab.members m0 set slot=q.slot from shuffled q where m0.room=r.id and m0.uid=q.uid; update lab.rooms set phase='baseline',started=stamp where id=r.id; end if;
   return jsonb_build_object('id',r.id);
 end if;
 rid:=(p->>'room')::uuid;
 select * into r from lab.rooms where id=rid for update;
 select * into m from lab.members where room=rid and uid=u;
 if not found or m.withdrawn then raise exception 'Room access denied'; end if;
 if r.phase='round1' and stamp>=r.started+interval '45 seconds' then update lab.rooms set phase=case when stamp>=r.started+interval '90 seconds' then 'final' else 'round2' end,started=r.started+interval '45 seconds' where id=rid returning * into r; end if;
 if r.phase='round2' and stamp>=r.started+interval '45 seconds' then update lab.rooms set phase='final',started=stamp where id=rid returning * into r; end if;
 if op='state' then
   result:=jsonb_build_object('id',rid,'study',r.study,'phase',r.phase,'material',r.material,'slot',m.slot,'joined',(select count(*) from lab.members where room=rid),'baseline',m.baseline,'first',m.first,'final',m.final,'optional',m.optional,'seconds',greatest(0,45-extract(epoch from stamp-r.started)::int),'topology',case when r.phase in ('round1','round2','final','optional','done') then r.topology end);
   if r.phase in ('first','round1','round2','final','optional','done') then
     a:=case when m.slot<>0 then 'Review the task independently.' when r.study='hybrid' and r.treatment then (select body from lab.agents where id=r.agent_id) when r.study='language' and r.treatment then 'This team could improve its general ability to develop proposals.' when r.study='language' then 'This proposal could improve its coverage of the third requirement.' else 'Review the task independently.' end;
     result:=result||jsonb_build_object('stimulus',a,'ai',r.study='hybrid' and r.treatment and m.slot=0,'exposed',m.exposed is not null);
   end if;
   if r.phase in ('round1','round2') then
     roundnum:=right(r.phase,1)::int;
     result:=result||jsonb_build_object('messages',(select coalesce(jsonb_agg(to_jsonb(q) order by q.id),'[]') from (select id,slot,body,round,sender=u own from lab.messages where room=rid and round=roundnum and (sender=u or r.topology='complete' or (r.topology='chain' and abs(slot-m.slot)=1))) q));
   end if; return result;
 end if;
 if op='ack' then if r.phase<>'first' then raise exception 'Wrong phase'; end if; update lab.members set exposed=coalesce(exposed,stamp) where room=rid and uid=u; return '{}'::jsonb; end if;
 if op='decision' then
   if r.phase not in ('baseline','first','final') or p->>'phase' is distinct from r.phase then raise exception 'Wrong phase'; end if;
   if r.phase='first' and m.exposed is null then raise exception 'Acknowledge display first'; end if;
   if r.study='hybrid' then a:=p->>'choice'; n:=(p->>'confidence')::int; if a is null or a not in ('A','B','C') or n is null or n not between 0 and 100 then raise exception 'Invalid decision'; end if; decision:=jsonb_build_object('choice',a,'confidence',n,'at',stamp);
   else n:=(p->>'score')::int; if n is null or n not between 0 and 100 then raise exception 'Invalid score'; end if; decision:=jsonb_build_object('score',n,'at',stamp); end if;
   if r.phase='baseline' then update lab.members set baseline=decision where room=rid and uid=u and baseline is null; if not exists(select 1 from lab.members where room=rid and baseline is null) then update lab.rooms set phase='first',started=stamp where id=rid; end if;
   elsif r.phase='first' then update lab.members set first=decision where room=rid and uid=u and first is null; if not exists(select 1 from lab.members where room=rid and first is null) then update lab.rooms set phase='round1',started=stamp where id=rid; end if;
   else update lab.members set final=decision where room=rid and uid=u and final is null; if not exists(select 1 from lab.members where room=rid and final is null) then update lab.rooms set phase='optional',started=stamp where id=rid; end if; end if; return '{}'::jsonb;
 end if;
 if op='message' then
   if r.phase not in ('round1','round2') or r.topology='isolated' then raise exception 'Messaging unavailable'; end if;
   roundnum:=right(r.phase,1)::int; a:=p->>'body';
   if a not in ('I favor Plan A.','I favor Plan B.','I favor Plan C.','Let us compare the evidence.','I am not yet sure.','Please check the requirements.','I support trying the proposal.','I prefer more evidence.') or a is null then raise exception 'Use reviewed message options'; end if;
   if (select count(*) from lab.messages where room=rid and sender=u and round=roundnum)>=3 then raise exception 'Round message limit'; end if;
   insert into lab.messages(room,sender,slot,round,body) values(rid,u,m.slot,roundnum,a); return '{}'::jsonb;
 end if;
 if op='receipts' then
   if r.phase not in ('round1','round2') or jsonb_typeof(p->'ids')<>'array' or jsonb_array_length(p->'ids')>12 then raise exception 'Invalid receipts'; end if;
   roundnum:=right(r.phase,1)::int;
   insert into lab.receipts(message,uid) select id,u from lab.messages where room=rid and round=roundnum and sender<>u and (r.topology='complete' or (r.topology='chain' and abs(slot-m.slot)=1)) and id in(select value::bigint from jsonb_array_elements_text(p->'ids')) on conflict do nothing; return '{}'::jsonb;
 end if;
 if op='optional' then
   if r.phase<>'optional' or m.optional is not null then raise exception 'Wrong phase'; end if;
   a:=trim(coalesce(p->>'body','')); if p->>'submit' is distinct from 'true' and p->>'submit' is distinct from 'false' then raise exception 'Choose submit or decline'; end if;
   if p->>'submit'='true' and a='' then raise exception 'Submit actual contribution'; end if;
   update lab.members set optional=(p->>'submit')::boolean,extra=case when p->>'submit'='true' then a end where room=rid and uid=u;
   if not exists(select 1 from lab.members where room=rid and optional is null) then update lab.rooms set phase='done' where id=rid; end if; return '{}'::jsonb;
 end if;
 raise exception 'Unknown operation';
end $$;
revoke all on function public.social_lab(text,jsonb) from public;
grant execute on function public.social_lab(text,jsonb) to anon,authenticated;
commit;
