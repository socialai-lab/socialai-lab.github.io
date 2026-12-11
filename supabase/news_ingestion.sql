-- Additive migration for existing SOCIAL-LAB projects. No existing records changed.
begin;
create table if not exists lab.news_ingest_credentials (
  id boolean primary key default true check (id),
  token_hash bytea not null,
  rotated_at timestamptz not null default now()
);
alter table lab.news_ingest_credentials enable row level security;
revoke all on lab.news_ingest_credentials from public, anon, authenticated;
create or replace function public.social_lab_news_ingest(ingest_key text, article jsonb)
returns jsonb language plpgsql security definer set search_path = pg_catalog, lab as $$
declare inserted integer; league_name text; source_name text; title_text text; link_text text; rights_text text; pub_text text;
begin
  if ingest_key is null or length(ingest_key) <> 64 or not exists (
    select 1 from lab.news_ingest_credentials where id and token_hash = sha256(convert_to(ingest_key, 'UTF8'))
  ) then raise exception 'Invalid news ingestion credential' using errcode='42501'; end if;
  if article is null or jsonb_typeof(article) <> 'object' or octet_length(article::text)>12000 then raise exception 'Invalid news payload'; end if;
  league_name:=article->>'league'; source_name:=trim(article->>'source'); title_text:=trim(article->>'title'); link_text:=article->>'url'; rights_text:=trim(article->>'rights'); pub_text:=coalesce(article->>'published','');
  if league_name is null or not exists(select 1 from lab.topics where lower(topic)=lower(league_name))
     or coalesce(length(source_name),0) not between 1 and 100
     or coalesce(length(title_text),0) not between 1 and 240
     or coalesce(length(link_text),0) not between 1 and 1500 or link_text !~ '^https://[^[:space:]]+$'
     or coalesce(length(rights_text),0) not between 1 and 500 or length(pub_text)>100
     or coalesce(article->>'mode','metadata') <> 'metadata' or coalesce(article->>'body','') <> '' then raise exception 'Invalid metadata'; end if;
  lock table lab.news in share row exclusive mode;
  if exists(select 1 from lab.news where url=link_text) then return jsonb_build_object('inserted',false); end if;
  if pg_database_size(current_database())>=350000000 or (select count(*) from lab.news)>=5000 then raise exception 'News storage guard reached'; end if;
  insert into lab.news(league,title,source,url,body,mode,rights,published,status)
  values(league_name,title_text,source_name,link_text,'','metadata',rights_text,pub_text,'pending') on conflict(url) do nothing;
  get diagnostics inserted = row_count;
  return jsonb_build_object('inserted',inserted=1);
end $$;
revoke all on function public.social_lab_news_ingest(text,jsonb) from public,anon,authenticated;
grant execute on function public.social_lab_news_ingest(text,jsonb) to anon;
commit;
notify pgrst, 'reload schema';
