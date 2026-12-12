-- Additive. Run after world_upgrade.sql. No changes to old study records or credentials.
begin;
create table if not exists lab.editorial_policy (source text primary key,region text not null,edition text not null,hosts text[] not null,auto_ok boolean not null default false,translate_ok boolean not null default false,summary_ok boolean not null default false);
create table if not exists lab.editorial_settings (id boolean primary key default true check(id),auto_publish boolean not null default false);
insert into lab.editorial_settings(id) values(true) on conflict do nothing;
create table if not exists lab.editorial_details (news_id bigint primary key references lab.news(id) on delete cascade, title_zh varchar(480),title_en varchar(480),translation_model varchar(160),author varchar(240),review_reason varchar(80) not null default 'manual_review',created timestamptz not null default now());
alter table lab.editorial_policy enable row level security;
alter table lab.editorial_settings enable row level security;
alter table lab.editorial_details enable row level security;
revoke all on lab.editorial_policy,lab.editorial_settings,lab.editorial_details from public,anon,authenticated;
insert into lab.editorial_policy(source,region,edition,hosts,auto_ok,translate_ok,summary_ok) values
('UN Geneva press releases','INT','Global',array['www.ungeneva.org','ungeneva.org'],true,false,false),
('Global Voices — English','INT','Global',array['globalvoices.org'],false,true,false),
('香港政府新闻公报 — 中文','CN','China',array['sc.isd.gov.hk','www.info.gov.hk'],true,false,true),
('Hong Kong Government — English','CN','China',array['www.info.gov.hk'],true,false,true),
('Global Voices — China','CN','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Japan','JP','Global',array['globalvoices.org'],false,true,false),
('Global Voices — South Korea','KR','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Africa','AF','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Latin America','LA','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Western Europe','EU','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Australia','AU','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Breaking news','INT','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Sports','INT','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Arts and culture','INT','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Economy and business','INT','Global',array['globalvoices.org'],false,true,false),
('Global Voices — Technology','INT','Global',array['globalvoices.org'],false,true,false),
('Global Voices — 简体中文','INT','Global',array['zhs.globalvoices.org'],false,true,false),
('UN Geneva — meeting summaries','INT','Global',array['www.ungeneva.org','ungeneva.org'],true,false,false),
('NSF — research news','NA','Global',array['www.nsf.gov','nsf.gov'],false,true,false),
('NASA — news','NA','Global',array['www.nasa.gov','nasa.gov'],false,true,false),
('阮一峰 — 科技爱好者周刊','CN','China',array['www.ruanyifeng.com','ruanyifeng.com'],false,false,false)
on conflict(source) do nothing;
insert into lab.editorial_policy(source,region,edition,hosts,auto_ok) values ('SAnews — South Africa','AF','Global',array['www.sanews.gov.za','sanews.gov.za'],true),('SAnews — Features','AF','Global',array['www.sanews.gov.za','sanews.gov.za'],true) on conflict(source) do nothing;
insert into lab.world_sources(source,region,edition) values
('UN Geneva press releases','INT','Global'),
('SAnews — South Africa','AF','Global'),
('SAnews — Features','AF','Global'),
('PIB India — Press Releases','SA','Global'),
('Japan Digital Agency','JP','Global'),
('NASA JPL','NA','Global'),
('NASA CNEOS','NA','Global'),
('Agência Brasil — latest','LA','Global'),
('中国新闻网 — 滚动新闻','CN','China'),
('中国新闻网 — 重要新闻','CN','China'),
('Korea.net English','KR','Global'),
('Korea.net 中文','KR','Global'),
('JAXA English','JP','Global'),
('Japan Cabinet Office','JP','Global'),
('The Conversation Australia','AU','Global'),
('The Conversation AU — Health','AU','Global'),
('The Conversation AU — Environment','AU','Global'),
('The Conversation Europe','EU','Global'),
('Global Voices — English','INT','Global'),
('ESPN NBA','NA','Global'),
('Google News discovery (not official CBA)','CN','Global'),
('TalkBasket','EU','Global'),
('TalkBasket','EU','Global'),
('ESPN WNBA','NA','Global'),
('ESPN NCAA','NA','Global'),
('arXiv cs.AI — research announcements','NA','Global'),
('arXiv cs.CL — research announcements','NA','Global'),
('BBC World','EU','Global'),
('The Guardian World','EU','Global'),
('Ars Technica','NA','Global'),
('Variety','NA','Global'),
('Billboard','NA','Global'),
('The Hollywood Reporter','NA','Global'),
('Mongabay — China','CN','Global'),
('Mongabay — North America','NA','Global'),
('Mongabay — Europe','EU','Global'),
('Mongabay — Japan','JP','Global'),
('Mongabay — India','SA','Global'),
('Mongabay — Indonesia','SEA','Global'),
('Mongabay — Africa','AF','Global'),
('Mongabay — Middle East','ME','Global'),
('Mongabay — Latin America','LA','Global'),
('Mongabay — Australia','AU','Global'),
('Mongabay — Oceania','OC','Global'),
('香港政府新闻公报 — 中文','CN','China'),
('Hong Kong Government — English','CN','China'),
('Global Voices — China','CN','Global'),
('Global Voices — Japan','JP','Global'),
('Global Voices — South Korea','KR','Global'),
('Global Voices — Africa','AF','Global'),
('Global Voices — Latin America','LA','Global'),
('Global Voices — Western Europe','EU','Global'),
('Global Voices — Australia','AU','Global'),
('Global Voices — Breaking news','INT','Global'),
('Global Voices — Sports','INT','Global'),
('Global Voices — Arts and culture','INT','Global'),
('Global Voices — Economy and business','INT','Global'),
('Global Voices — Technology','INT','Global'),
('Global Voices — 简体中文','INT','Global'),
('UN Geneva — meeting summaries','INT','Global'),
('NSF — research news','NA','Global'),
('NASA — news','NA','Global'),
('中国新闻网 — 社会','CN','China'),
('中国新闻网 — 财经','CN','China'),
('中国新闻网 — 生活','CN','China'),
('中国新闻网 — 健康','CN','China'),
('中国新闻网 — 大湾区','CN','China'),
('中国新闻网 — 文娱','CN','China'),
('中国新闻网 — 体育','CN','China'),
('中国新闻网 — 教育','CN','China'),
('中国新闻网 — 国际','CN','China'),
('中国新闻网 — 法治','CN','China'),
('阮一峰 — 科技爱好者周刊','CN','China')
on conflict(source) do nothing;

-- The old scoped endpoint validates the credential and payload and preserves dedup/storage guards.
create or replace function public.social_lab_editorial_ingest(ingest_key text, article jsonb)
returns jsonb language plpgsql security definer set search_path=pg_catalog,lab as $$
declare z jsonb; n lab.news%rowtype; pol lab.editorial_policy%rowtype; host text; author_text text; tz text; te text; model_text text; summ text; publish_ok boolean:=false; reason text:='manual_review';
begin
 if article is null or jsonb_typeof(article)<>'object' or octet_length(article::text)>22000 then raise exception 'Invalid editorial payload'; end if;
 z:=public.social_lab_news_ingest(ingest_key,article - array['title_zh','title_en','translation_model','author','summary']);
 select * into n from lab.news where url=article->>'url';
 -- Never change a previously imported item's source/title/status or enrich a different publisher's duplicate.
 if not found or n.source<>article->>'source' or n.title<>article->>'title' then return z; end if;
 select * into pol from lab.editorial_policy where source=n.source;
 host:=lower(substring(n.url from '^https://([A-Za-z0-9.-]+)(?:/|$)'));
 author_text:=nullif(left(trim(coalesce(article->>'author','')),240),'');
 if pol.source is not null and host=any(pol.hosts) then
   if pol.translate_ok and n.status='pending' and (n.source not like 'Global Voices%' or author_text is not null) then
    tz:=nullif(left(trim(coalesce(article->>'title_zh','')),480),''); te:=nullif(left(trim(coalesce(article->>'title_en','')),480),'');
    model_text:=nullif(left(trim(coalesce(article->>'translation_model','')),160),'');
    if model_text is null then tz:=null;te:=null;end if;
   end if;
   -- Only original public-data feed text, not scraped articles. Always manual review for summaries.
   if pol.summary_ok and (z->>'inserted')::boolean then
    summ:=nullif(trim(coalesce(article->>'summary','')),'');
    if summ is not null and length(summ)<=12000 then update lab.news set body=summ,mode='feed_summary' where id=n.id; end if;
   end if;
   -- Source-bound metadata auto-publication, explicit opt-in, no synthetic tests or unverifiable publication dates.
   if pol.auto_ok and summ is null and (z->>'inserted')::boolean and n.published ~ '^\d{4}-\d{2}-\d{2}T' and n.title !~* '(https?://|[[:alnum:]._%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,}|synthetic test)' and (select auto_publish from lab.editorial_settings where id) then
     publish_ok:=true;reason:='approved_source_metadata';
     update lab.news set status='approved' where id=n.id and status='pending';
   end if;
 end if;
 -- Cache original byline and translation, never replace original headline; hidden items remain hidden.
 if (z->>'inserted')::boolean or (pol.translate_ok and host=any(pol.hosts) and (tz is not null or te is not null)) then
  insert into lab.editorial_details(news_id,title_zh,title_en,translation_model,author,review_reason) values(n.id,tz,te,model_text,author_text,reason)
   on conflict(news_id) do update set title_zh=coalesce(lab.editorial_details.title_zh,excluded.title_zh),title_en=coalesce(lab.editorial_details.title_en,excluded.title_en),translation_model=coalesce(lab.editorial_details.translation_model,excluded.translation_model),author=coalesce(lab.editorial_details.author,excluded.author);
 end if;
 return z||jsonb_build_object('auto_published',publish_ok,'needs_translation',coalesce(pol.translate_ok and host=any(pol.hosts) and n.status='pending' and (n.source not like 'Global Voices%' or author_text is not null) and not exists(select 1 from lab.editorial_details where news_id=n.id and (title_zh is not null or title_en is not null)),false));
end $$;
revoke all on function public.social_lab_editorial_ingest(text,jsonb) from public,anon,authenticated;
grant execute on function public.social_lab_editorial_ingest(text,jsonb) to anon;
create or replace function public.social_lab_editorial(op text,p jsonb default '{}'::jsonb) returns jsonb language plpgsql security definer set search_path=pg_catalog,lab as $$
declare x bigint; z jsonb;
begin
 if octet_length(p::text)>4000 then raise exception 'Payload too large'; end if;
 if op='detail' then
   x:=(p->>'id')::bigint;
   if not exists(select 1 from lab.news where id=x and status='approved') then return '{}'::jsonb;end if;
   return coalesce((select jsonb_build_object('title_zh',title_zh,'title_en',title_en,'translation_model',translation_model,'author',author) from lab.editorial_details where news_id=x),'{}');
 end if;
 if not exists(select 1 from lab.admins where uid=auth.uid()) then raise exception 'Administrator required';end if;
 if op='settings' then return jsonb_build_object('auto_publish',(select auto_publish from lab.editorial_settings where id),'sources',(select count(*) from lab.editorial_policy where auto_ok),'pending_translations',coalesce((select jsonb_agg(to_jsonb(q)) from (select n.id,n.title,n.source,n.url,d.title_zh,d.title_en,d.author,d.translation_model from lab.editorial_details d join lab.news n on n.id=d.news_id where n.status='pending' and (d.title_zh is not null or d.title_en is not null) order by n.id limit 20)q),'[]'),'recent_auto',coalesce((select jsonb_agg(to_jsonb(q)) from (select n.id,n.title,n.source,d.created from lab.editorial_details d join lab.news n on n.id=d.news_id where d.review_reason='approved_source_metadata' and n.status='approved' order by d.created desc limit 15)q),'[]'));end if;
 if op='set' then update lab.editorial_settings set auto_publish=coalesce((p->>'enabled')::boolean,false) where id;return '{}'::jsonb;end if;
 if op='batch_metadata' then
  with eligible as (select n.id from lab.news n join lab.editorial_policy e on e.source=n.source where n.status='pending' and n.mode='metadata' and n.body='' and e.auto_ok and lower(substring(n.url from '^https://([A-Za-z0-9.-]+)(?:/|$)'))=any(e.hosts) and n.published ~ '^\d{4}-\d{2}-\d{2}T' and n.title !~* '(https?://|synthetic test|[[:alnum:]._%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,})' order by n.id limit 20), changed as (update lab.news n set status='approved' from eligible e where n.id=e.id returning n.id) select jsonb_build_object('approved',count(*)) into z from changed;return z;
 end if;
 if op='hide' then update lab.news set status='hidden' where id=(p->>'id')::bigint;return '{}'::jsonb;end if;
 raise exception 'Unknown operation';
end $$;
revoke all on function public.social_lab_editorial(text,jsonb) from public,anon,authenticated;
grant execute on function public.social_lab_editorial(text,jsonb) to anon,authenticated;
create or replace function public.social_lab_world(op text,p jsonb default '{}'::jsonb) returns jsonb language plpgsql security definer set search_path=pg_catalog,lab as $$
declare r text:=coalesce(p->>'region','All'); cat text:=coalesce(p->>'category','All'); top text:=coalesce(p->>'topic','All'); b bigint:=coalesce((p->>'before')::bigint,9223372036854775807); f text:=coalesce(p->>'format','All'); k text:=coalesce(p->>'kind','news');
begin
 if octet_length(p::text)>8000 then raise exception 'Payload too large'; end if;
 if r not in ('All','China','Global','CN','NA','EU','JP','KR','SA','SEA','AF','ME','LA','AU','OC','INT','Unknown') then raise exception 'Invalid region'; end if;
 if op='assign_region' then
  if not exists(select 1 from lab.admins where uid=auth.uid()) then raise exception 'Administrator required'; end if;
  if r in ('All','China','Global') then raise exception 'Choose a single region'; end if;
  insert into lab.world_news_region(news_id,region) select id,r from lab.news where url=p->>'url' on conflict(news_id) do update set region=excluded.region;
  return '{}'::jsonb;
 end if;
 if op not in ('feed','today','focus') or k not in ('news','post') then raise exception 'Unknown operation'; end if;
 if k='post' and op='feed' then
  return coalesce((select jsonb_agg(to_jsonb(q)) from (select id,alias,domain as category,coalesce(topic,domain) as topic,title,left(body,240) as body,format,created from lab.posts where status='approved' and (cat='All' or domain=cat) and (top='All' or coalesce(topic,domain)=top or (jsonb_typeof(p->'topics')='array' and (p->'topics') ? coalesce(topic,domain))) and (f='All' or format=f) and id<b order by id desc limit 12)q),'[]');
 end if;
 return coalesce((select jsonb_agg(to_jsonb(q)) from (select n.id,coalesce(t.category,'General') as category,n.league as topic,n.title,n.source,n.url,n.mode,n.published,n.created,n.cover,n.cover_credit,d.title_zh,d.title_en,d.translation_model,d.author, (select count(*) from lab.replies rr where rr.news_id=n.id and rr.status='approved' and rr.created>now()-interval '7 days') as discussions,coalesce(o.region,s.region,'Unknown') as region from lab.news n left join lab.editorial_details d on d.news_id=n.id left join lab.topics t on lower(t.topic)=lower(n.league) left join lab.world_sources s on s.source=n.source left join lab.world_news_region o on o.news_id=n.id where n.status='approved' and (op='feed' or n.source<>'SOCIAL-LAB TEST') and (r='All' or (r='Global' and coalesce(s.edition,case when o.region is not null and o.region<>'Unknown' then case when o.region='CN' then 'China' else 'Global' end end)='Global') or (r='China' and coalesce(s.edition,case when o.region='CN' then 'China' end)='China') or coalesce(o.region,s.region,'Unknown')=r) and (cat='All' or coalesce(t.category,'General')=cat) and (top='All' or n.league=top or (jsonb_typeof(p->'topics')='array' and (p->'topics') ? n.league)) and n.id<b and (op<>'focus' or (left(n.published,10)>=to_char((now() at time zone 'UTC')-interval '7 days','YYYY-MM-DD') and left(n.published,10)<=to_char(now() at time zone 'UTC','YYYY-MM-DD'))) and (op<>'today' or left(n.published,10)=to_char(now() at time zone 'UTC','YYYY-MM-DD')) order by case when op='focus' then (select count(*) from lab.replies rr where rr.news_id=n.id and rr.status='approved' and rr.created>now()-interval '7 days') end desc nulls last,case when op in ('today','focus') then n.published end desc,n.id desc limit 12)q),'[]');
end $$;
revoke all on function public.social_lab_world(text,jsonb) from public,anon,authenticated;
grant execute on function public.social_lab_world(text,jsonb) to anon,authenticated;
commit;
notify pgrst,'reload schema';
