-- Additive migration. Run on existing SOCIAL-LAB after setup.sql. Keeps users, settings, experiments and published content.
begin;
create table if not exists lab.topics(category varchar(20) not null, topic varchar(32) primary key);
insert into lab.topics(category,topic) values
('Sports','Sports'),
('Sports','NBA'),
('Sports','CBA'),
('Sports','EuroLeague'),
('Sports','FIBA'),
('Sports','WNBA'),
('Sports','NCAA'),
('Sports','Other basketball'),
('Sports','Football'),
('Sports','Tennis'),
('Sports','Motorsport'),
('Sports','Athletics'),
('Sports','Other sports'),
('Science','Science'),
('Science','Physics'),
('Science','Space'),
('Science','Biology'),
('Science','Earth science'),
('Technology','Technology'),
('Technology','AI'),
('Technology','Robotics'),
('Technology','Computing'),
('Technology','Communications'),
('Technology','Energy'),
('Health','Health'),
('Health','Public health'),
('Health','Medicine'),
('Health','Exercise'),
('Education','Education'),
('Education','Learning'),
('Education','Higher education'),
('Education','Schools'),
('Economy','Economy'),
('Economy','Markets'),
('Economy','Work'),
('Economy','Industry'),
('Environment','Environment'),
('Environment','Climate'),
('Environment','Oceans'),
('Environment','Conservation'),
('World','World'),
('World','International'),
('World','Public policy'),
('Culture','Culture'),
('Culture','Arts'),
('Culture','Media'),
('Culture','Entertainment'),
('Community','Community'),
('Community','Society'),
('Community','Collaboration'),
('Community','Daily life'),
('Research','Research'),
('Research','Methods'),
('Research','Papers'),
('Research','Ideas'),
('General','General')on conflict(topic) do nothing;
alter table lab.posts add column if not exists topic varchar(32);
alter table lab.posts add column if not exists format varchar(10) not null default 'idea' check(format in ('idea','debate','poll'));
alter table lab.posts add column if not exists choices jsonb;
alter table lab.replies add column if not exists stance varchar(12) not null default 'open' check(stance in ('open','support','challenge','question'));
alter table lab.news add column if not exists cover varchar(180);
alter table lab.news add column if not exists cover_credit varchar(300);
alter table lab.settings add column if not exists auto_review boolean not null default false;
create table if not exists lab.votes(post_id bigint not null references lab.posts(id) on delete cascade, uid uuid not null references lab.people(uid) on delete cascade, choice smallint not null check(choice between 0 and 3), created timestamptz not null default now(), primary key(post_id,uid));
create index if not exists sl_vote_uid on lab.votes(uid);
create table if not exists lab.review_marks(kind varchar(8) not null check(kind in ('post','reply')), item bigint not null, reason varchar(40) not null, created timestamptz default now(), primary key(kind,item));
create table if not exists lab.reports(kind varchar(8) not null check(kind in ('post','reply','news')), item bigint not null, uid uuid not null references lab.people(uid) on delete cascade, reason varchar(24) not null, created timestamptz not null default now(), primary key(kind,item,uid));
create index if not exists sl_report_uid on lab.reports(uid);
create index if not exists sl_post_topic on lab.posts(status,topic,id desc);
-- All new tables are private. RPCs enforce permissions.
alter table lab.topics enable row level security;
alter table lab.votes enable row level security;
alter table lab.review_marks enable row level security;
alter table lab.reports enable row level security;
revoke all on lab.topics,lab.votes,lab.review_marks,lab.reports from public,anon,authenticated;
-- Conservative no-cost rule engine. No model, no external data transfer. Flagged text stays pending.
create or replace function lab.community_review() returns trigger language plpgsql security definer set search_path=pg_catalog,lab as $$
declare content text; flag text; enabled boolean;
begin
 if new.status is distinct from 'pending' then return new; end if;
 select auto_review into enabled from lab.settings where id;
 content:=coalesce(new.alias,'')||' '||coalesce(new.body,'');
 if tg_table_name='posts' then content:=content||' '||coalesce(new.title,'')||' '||coalesce(new.choices::text,''); end if;
 if content ~* '(https?://|www\.|[[:alnum:]_.%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,}|[0-9][0-9 ()+.-]{7,}[0-9])' then flag:='link_or_contact';
 elsif content ~* '(kill yourself|doxx|death threat|fuck|stupid|idiot|slur|自杀吧|去死|人肉|傻逼|操你|滚蛋|赌博|博彩|加微信|裸照)' then flag:='safety_review';
 elsif char_length(trim(new.body))<8 or content ~ '(.)\1{8,}' then flag:='short_or_repeat';
 else flag:='manual_queue'; if enabled then new.status:='approved'; flag:='auto_low_risk'; end if; end if;
 insert into lab.review_marks(kind,item,reason) values(case when tg_table_name='posts' then 'post' else 'reply' end,new.id,flag) on conflict do nothing;
 return new;
end $$;
revoke all on function lab.community_review() from public,anon,authenticated;
drop trigger if exists sl_review_post on lab.posts;
create trigger sl_review_post before insert on lab.posts for each row execute function lab.community_review();
drop trigger if exists sl_review_reply on lab.replies;
create trigger sl_review_reply before insert on lab.replies for each row execute function lab.community_review();
-- Returns public article cards, not raw participant identities, votes or private records.
create or replace function public.social_lab_community(op text,p jsonb default '{}'::jsonb) returns jsonb language plpgsql security definer set search_path=pg_catalog,lab as $$
declare u uuid:=auth.uid(); adm boolean:=exists(select 1 from lab.admins where uid=u); s lab.settings%rowtype; person lab.people%rowtype; k text; cat text; topicname text; f text; a text; b text; st text; r text; c jsonb; x bigint; n int; item record; z jsonb; b4 bigint; ts timestamptz:=clock_timestamp();
begin
 if octet_length(p::text)>60000 then raise exception 'Payload too large'; end if;
 select * into s from lab.settings where id;
 k:=coalesce(p->>'kind','post'); cat:=coalesce(p->>'category','All'); topicname:=coalesce(p->>'topic','All'); f:=coalesce(p->>'format','All');
 if op='feed' then
   if k not in ('post','news') then raise exception 'Invalid kind'; end if;
   b4:=coalesce((p->>'before')::bigint,9223372036854775807);
   if k='post' then return coalesce((select jsonb_agg(to_jsonb(q)) from (select id,alias,domain as category,coalesce(topic,domain) as topic,title,left(body,240) as body,format,created from lab.posts where status='approved' and (cat='All' or domain=cat) and (topicname='All' or coalesce(topic,domain)=topicname) and (f='All' or format=f) and id<b4 order by id desc limit 12)q),'[]'); end if;
   return coalesce((select jsonb_agg(to_jsonb(q)) from (select n0.id,coalesce(t.category,case when n0.league in ('Other Basketball','Other Sports') then 'Sports' else 'General' end) as category,n0.league as topic,n0.title,n0.source,n0.url,n0.mode,n0.published,n0.created,n0.cover,n0.cover_credit from lab.news n0 left join lab.topics t on lower(t.topic)=lower(n0.league) where n0.status='approved' and (cat='All' or coalesce(t.category,case when n0.league in ('Other Basketball','Other Sports') then 'Sports' else 'General' end)=cat) and (topicname='All' or lower(n0.league)=lower(topicname)) and n0.id<b4 order by n0.id desc limit 12)q),'[]');
 end if;
 if op='today' then
   -- UTC publication dates supplied by feed or administrator; never label undated imports as today's news.
   return coalesce((select jsonb_agg(to_jsonb(q)) from (select n0.id,coalesce(t.category,'General') as category,n0.league as topic,n0.title,n0.source,n0.url,n0.mode,n0.published,n0.created,n0.cover,n0.cover_credit from lab.news n0 left join lab.topics t on lower(t.topic)=lower(n0.league) where n0.status='approved' and left(n0.published,10)=to_char(now() at time zone 'UTC','YYYY-MM-DD') order by n0.published desc,n0.id desc limit 12)q),'[]');
 end if;
 if op='read' then
   if k not in ('post','news') then raise exception 'Invalid kind'; end if;
   x:=(p->>'id')::bigint;
   z:=public.social_lab('read',jsonb_build_object('kind',k,'id',x,'before',p->'before'));
   if k='news' then
     select cover,cover_credit into item from lab.news where id=x; z:=z||jsonb_build_object('cover',item.cover,'cover_credit',item.cover_credit);
   end if;
   if k='post' then
     select format,choices,topic into item from lab.posts where id=x;
     z:=z||jsonb_build_object('format',item.format,'choices',item.choices,'topic',item.topic,'my_vote',(select choice from lab.votes where post_id=x and uid=u));
     -- Show distribution only after a vote; suppress very small counts, and never return voters.
     if item.format='poll' and (adm or exists(select 1 from lab.votes where post_id=x and uid=u)) and (select count(*) from lab.votes where post_id=x)>=5 then
       z:=z||jsonb_build_object('vote_counts',(select jsonb_agg(q.n order by q.i) from (select g.i,(select count(*) from lab.votes v where v.post_id=x and v.choice=g.i) as n from generate_series(0,jsonb_array_length(item.choices)-1) as g(i)) q));
     end if;
   end if;
   z:=jsonb_set(z,'{replies}',coalesce((select jsonb_agg(q.val||jsonb_build_object('stance',rr.stance) order by q.ord) from jsonb_array_elements(z->'replies') with ordinality q(val,ord) join lab.replies rr on rr.id=(q.val->>'id')::bigint),'[]'::jsonb));
   return z;
 end if;
 if left(op,6)='admin_' then
   if not adm then raise exception 'Administrator required'; end if;
   if op='admin_review_settings' then return jsonb_build_object('enabled',s.auto_review,'recent',coalesce((select jsonb_agg(to_jsonb(q)) from (select m.kind,m.item,m.reason,m.created,case when m.kind='post' then pp.title else rr.body end as title,coalesce(pp.status,rr.status) as status from lab.review_marks m left join lab.posts pp on m.kind='post' and pp.id=m.item left join lab.replies rr on m.kind='reply' and rr.id=m.item where m.reason='auto_low_risk' and coalesce(pp.status,rr.status)='approved' order by m.created desc limit 20)q),'[]'),'reports',coalesce((select jsonb_agg(to_jsonb(q)) from (select r0.kind,r0.item,count(*) as count,max(r0.created) as created,case when r0.kind='post' then (select title from lab.posts where id=r0.item) when r0.kind='reply' then (select body from lab.replies where id=r0.item) else (select title from lab.news where id=r0.item) end as title from lab.reports r0 group by r0.kind,r0.item order by max(r0.created) desc limit 30)q),'[]')); end if;
   if op='admin_auto_review' then update lab.settings set auto_review=coalesce((p->>'enabled')::boolean,false); return '{}'::jsonb; end if;
   if op='admin_clear_reports' then delete from lab.reports where kind=k and item=(p->>'id')::bigint; return '{}'::jsonb; end if;
   if op in ('admin_news_detail','admin_news_create') then
     x:=(p->>'id')::bigint; a:=coalesce(p->>'published',''); b:=coalesce(p->>'cover',''); r:=trim(coalesce(p->>'credit',''));
     if a<>'' and a !~ '^\d{4}-\d{2}-\d{2}$' then raise exception 'Use UTC date YYYY-MM-DD'; end if;
     if a<>'' then perform a::date; end if;
     if b<>'' and (b !~ '^covers/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$' or r='') then raise exception 'Use authorized local cover and credit'; end if;
     if op='admin_news_create' then
       if pg_database_size(current_database())>=350000000 then raise exception 'Storage guard: submissions paused'; end if;
       if coalesce(length(trim(p->>'source')),0)=0 then raise exception 'Publisher required'; end if;
       if not exists(select 1 from lab.topics where lower(topic)=lower(p->>'league')) then raise exception 'Invalid topic'; end if;
       lock table lab.news in share row exclusive mode;
       if exists(select 1 from lab.news where url=p->>'url') then raise exception 'This source URL is already imported'; end if;
       perform public.social_lab('admin_news',p);
       select id into x from lab.news where url=p->>'url';
     end if;
     update lab.news set published=a,cover=nullif(b,''),cover_credit=nullif(r,'') where id=x; if not found then raise exception 'News missing'; end if; return '{}'::jsonb;
   end if;
   raise exception 'Unknown admin operation';
 end if;
 if u is null then raise exception 'Anonymous session required'; end if;
 select * into person from lab.people where uid=u for update;
 if not found or person.withdrawn or adm then raise exception 'Active participant required'; end if;
 if not s.discussion then raise exception 'Discussion closed'; end if;
 if pg_database_size(current_database())>=350000000 then raise exception 'Storage guard: submissions paused'; end if;
 if op='post' then
   a:=trim(coalesce(p->>'body','')); b:=trim(coalesce(p->>'title','')); f:=coalesce(p->>'format','idea'); c:=p->'choices';
   if not exists(select 1 from lab.topics where category=cat and topic=topicname) or char_length(a) not between 1 and 600 or char_length(b) not between 1 and 160 or f not in ('idea','poll','debate') then raise exception 'Invalid post'; end if;
   if f='poll' then
     if c is null or jsonb_typeof(c)<>'array' then raise exception 'Poll options required'; end if;
     if jsonb_array_length(c) not between 2 and 4 or exists(select 1 from jsonb_array_elements(c) v where jsonb_typeof(v)<>'string' or char_length(trim(v#>>'{}')) not between 1 and 80) then raise exception 'Use two to four short options'; end if;
     if (select count(distinct lower(trim(v))) from jsonb_array_elements_text(c) v)<>jsonb_array_length(c) then raise exception 'Options must differ'; end if;
   else c:=null; end if;
   if (select count(*) from lab.posts where author=u)>=2 or exists(select 1 from lab.posts where author=u and created>ts-interval '1 minute') then raise exception 'Posting quota reached'; end if;
   insert into lab.posts(author,alias,domain,topic,title,body,format,choices) values(u,person.alias,cat,topicname,b,a,f,c) returning id,status into x,st;
   return jsonb_build_object('id',x,'status',st);
 end if;
 if op='reply' then
   x:=(p->>'id')::bigint; a:=trim(coalesce(p->>'body','')); st:=coalesce(p->>'stance','open');
   if char_length(a) not between 1 and 300 or st not in ('open','support','challenge','question') then raise exception 'Invalid reply'; end if;
   if (select count(*) from lab.replies where author=u)>=5 or (select count(*) from lab.replies where author=u and created>ts-interval '1 minute')>=2 then raise exception 'Reply quota reached'; end if;
   if k='news' and exists(select 1 from lab.news where id=x and status='approved') then insert into lab.replies(author,alias,news_id,body,stance) values(u,person.alias,x,a,st) returning id,status into x,st;
   elsif k='post' and exists(select 1 from lab.posts where id=x and status='approved') then insert into lab.replies(author,alias,post_id,body,stance) values(u,person.alias,x,a,st) returning id,status into x,st;
   else raise exception 'Discussion unavailable'; end if;
   return jsonb_build_object('id',x,'status',st);
 end if;
 if op='vote' then
   x:=(p->>'id')::bigint; n:=(p->>'choice')::int;
   if not exists(select 1 from lab.posts where id=x and status='approved' and format='poll' and n>=0 and n<jsonb_array_length(choices)) then raise exception 'Invalid poll or choice'; end if;
   if (select count(*) from lab.votes where uid=u)>=20 then raise exception 'Vote quota reached'; end if;
   insert into lab.votes(post_id,uid,choice) values(x,u,n) on conflict do nothing;
   return '{}'::jsonb;
 end if;
 if op='report' then
   x:=(p->>'id')::bigint; r:=p->>'reason';
   if r is null or r not in ('abuse','privacy','spam','other') then raise exception 'Invalid report'; end if;
   if not ((k='post' and exists(select 1 from lab.posts where id=x and status='approved')) or (k='news' and exists(select 1 from lab.news where id=x and status='approved')) or (k='reply' and exists(select 1 from lab.replies where id=x and status='approved'))) then raise exception 'Unavailable'; end if;
   if (select count(*) from lab.reports where uid=u)>=10 then raise exception 'Report quota reached'; end if;
   insert into lab.reports(kind,item,uid,reason) values(k,x,u,r) on conflict do nothing; return '{}'::jsonb;
 end if;
 raise exception 'Unknown community operation';
end $$;
revoke all on function public.social_lab_community(text,jsonb) from public;
grant execute on function public.social_lab_community(text,jsonb) to anon,authenticated;
create or replace function lab.community_withdraw() returns trigger language plpgsql security definer set search_path=pg_catalog,lab as $$
begin
 if new.withdrawn and not old.withdrawn then delete from lab.votes where uid=new.uid; delete from lab.reports where uid=new.uid; end if; return new;
end $$;
revoke all on function lab.community_withdraw() from public,anon,authenticated;
drop trigger if exists sl_community_withdraw on lab.people;
create trigger sl_community_withdraw after update of withdrawn on lab.people for each row execute function lab.community_withdraw();
commit;
notify pgrst, 'reload schema';
