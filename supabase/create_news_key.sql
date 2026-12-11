-- Run once AFTER news_ingestion.sql. Running again rotates the key.
-- Copy the returned key privately to GitHub Actions Secrets. Never commit it.
with new_key as materialized (
  select replace(gen_random_uuid()::text || gen_random_uuid()::text,'-','') as token
), saved as (
  insert into lab.news_ingest_credentials(id,token_hash,rotated_at)
  select true,sha256(convert_to(token,'UTF8')),now() from new_key
  on conflict(id) do update set token_hash=excluded.token_hash,rotated_at=excluded.rotated_at
  returning id
)
select token as news_ingest_key from new_key cross join saved;
