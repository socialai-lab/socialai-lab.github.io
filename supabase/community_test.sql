-- Disposable database only: run after bootstrap_test.sql, setup.sql, test.sql,
-- community_upgrade.sql, news_ingestion.sql. Never run on the real project.
\set ON_ERROR_STOP on
begin;
insert into auth.users(id) select ('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid from generate_series(100,106)i;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.social_lab_community('admin_auto_review','{"enabled":false}');
select public.social_lab('admin_settings','{"discussion":true,"recruitment":false}');
do $$ declare u uuid; result jsonb; pid bigint; replyid bigint; n bigint; denied boolean; begin
 for i in 100..106 loop
  u:=('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid;
  perform set_config('request.jwt.claim.sub',u::text,true);
  perform public.social_lab('enroll','{"adult":true,"consent":true}');
 end loop;
 perform set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000100',true);
 result:=public.social_lab_community('post','{"category":"Technology","topic":"AI","title":"Test evidence poll","body":"A synthetic question about the evidence.","format":"poll","choices":["Compare sources","Check assumptions"]}');pid:=(result->>'id')::bigint;
 if result->>'status'<>'pending' then raise exception 'Manual moderation default failed';end if;
 if jsonb_array_length(public.social_lab_community('feed','{"kind":"post","category":"Technology","topic":"AI"}'))<>0 then raise exception 'Pending poll leak';end if;
 denied:=false;begin perform public.social_lab_community('admin_review_settings');exception when others then denied:=true;end;if not denied then raise exception 'Admin RPC leak';end if;
 perform set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
 perform public.social_lab('admin_review',jsonb_build_object('kind','post','id',pid,'status','approved'));
 perform public.social_lab_community('admin_auto_review','{"enabled":true}');
 for i in 101..105 loop
  u:=('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid;perform set_config('request.jwt.claim.sub',u::text,true);
  result:=public.social_lab_community('read',jsonb_build_object('kind','post','id',pid));if result ? 'vote_counts' then raise exception 'Pre-vote totals leaked';end if;
  perform public.social_lab_community('vote',jsonb_build_object('id',pid,'choice',i%2));
  perform public.social_lab_community('vote',jsonb_build_object('id',pid,'choice',1-i%2));
 end loop;
 if (select count(*) from lab.votes where post_id=pid)<>5 then raise exception 'Duplicate ballot accepted';end if;
 result:=public.social_lab_community('read',jsonb_build_object('kind','post','id',pid));if result->'vote_counts' is distinct from '[2,3]'::jsonb then raise exception 'Wrong poll totals: %',result;end if;
 result:=public.social_lab_community('reply',jsonb_build_object('kind','post','id',pid,'body','We should compare independent evidence.','stance','challenge'));replyid:=(result->>'id')::bigint;
 if result->>'status'<>'approved' then raise exception 'Clean review failed';end if;
 result:=public.social_lab_community('reply',jsonb_build_object('kind','post','id',pid,'body','Contact me at synthetic@example.com.','stance','open'));if result->>'status'<>'pending' then raise exception 'Privacy review failed';end if;
 result:=public.social_lab_community('read',jsonb_build_object('kind','post','id',pid));if result->'replies'->0->>'stance'<>'challenge' or jsonb_array_length(result->'replies')<>1 then raise exception 'Reply visibility failed';end if;
 perform public.social_lab_community('report',jsonb_build_object('kind','reply','id',replyid,'reason','other'));
 perform public.social_lab('withdraw');if exists(select 1 from lab.votes where uid=auth.uid()) then raise exception 'Withdrawal ballot cleanup failed';end if;
 perform set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',true);
 perform public.social_lab_community('admin_news_create',jsonb_build_object('league','Space','title','Synthetic UI news','source','Test','url','https://example.com/synthetic-community-news','mode','research_brief','body','Synthetic test content','rights','Synthetic test','published',to_char(now() at time zone 'UTC','YYYY-MM-DD')));
 select id into n from lab.news where url='https://example.com/synthetic-community-news';perform public.social_lab('admin_review',jsonb_build_object('kind','news','id',n,'status','approved'));
 result:=public.social_lab_community('today');if not exists(select 1 from jsonb_array_elements(result) q where (q->>'id')::bigint=n and q->>'category'='Science') then raise exception 'Today category/date failed';end if;
end $$;
-- Credentials for news importer: fixed dummy value only in this disposable transaction.
insert into lab.news_ingest_credentials(id,token_hash) values(true,sha256(convert_to(repeat('a',64),'UTF8'))) on conflict(id) do update set token_hash=excluded.token_hash;
select public.social_lab_news_ingest(repeat('a',64),'{"league":"International","title":"Synthetic ingestion test","source":"TEST","url":"https://example.com/synthetic-rss","rights":"Synthetic test","published":"2026-12-11"}');
do $$begin if (select status from lab.news where url='https://example.com/synthetic-rss')<>'pending' then raise exception 'News review bypass';end if;end$$;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
do $$begin if has_table_privilege('anon',(select c.oid from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='lab' and c.relname='votes'),'SELECT') or has_schema_privilege('anon','lab','USAGE') then raise exception 'Private data privilege leak';end if;end$$;
select public.social_lab_community('feed','{"kind":"news","category":"Science"}');
reset role;
rollback;
select 'Community migration checks passed' result;
