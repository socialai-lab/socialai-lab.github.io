-- Disposable integration database only. Never run on production.
\set ON_ERROR_STOP on
begin;
insert into lab.news_ingest_credentials(id,token_hash) values(true,sha256(convert_to(repeat('a',64),'UTF8'))) on conflict(id) do update set token_hash=excluded.token_hash;
update lab.editorial_settings set auto_publish=false where id;
do $$ declare a jsonb; z jsonb; x bigint; denied boolean:=false; dt text:=to_char(now() at time zone 'UTC','YYYY-MM-DD"T"HH24:MI:SS"Z"'); begin
 a:=jsonb_build_object('league','Society','source','Global Voices — Japan','title','EDITORIAL DEMO original','url','https://globalvoices.org/editorial-test-unique','rights','Disposable test only','published',dt,'author','Test author');
 z:=public.social_lab_editorial_ingest(repeat('a',64),a);if not (z->>'inserted')::boolean or not (z->>'needs_translation')::boolean then raise exception 'Ingest translation candidate'; end if;
 select id into x from lab.news where url=a->>'url';
 if public.social_lab_editorial('detail',jsonb_build_object('id',x))<>'{}'::jsonb then raise exception 'Pending leak';end if;
 z:=public.social_lab_editorial_ingest(repeat('a',64),a||'{"title_zh":"测试译文","translation_model":"test-only"}'::jsonb);
 if (z->>'inserted')::boolean or (z->>'needs_translation')::boolean then raise exception 'Dedup/cache';end if;
 update lab.news set status='approved' where id=x;
 z:=public.social_lab_editorial('detail',jsonb_build_object('id',x));if z->>'title_zh'<>'测试译文' then raise exception 'Translation unavailable';end if;
 if not exists(select 1 from jsonb_array_elements(public.social_lab_world('focus','{"region":"JP"}')) q where q->>'url'=a->>'url') then raise exception 'Focus region';end if;
 a:=a||jsonb_build_object('source','SAnews — South Africa','url','https://www.sanews.gov.za/editorial-test-off','title','EDITORIAL DEMO opt-in off');
 z:=public.social_lab_editorial_ingest(repeat('a',64),a);if (z->>'auto_published')::boolean then raise exception 'Automatic publication not opt-in';end if;
 update lab.editorial_settings set auto_publish=true where id;
 a:=a||jsonb_build_object('url','https://www.sanews.gov.za/editorial-test-on','title','EDITORIAL DEMO opt-in on');
 z:=public.social_lab_editorial_ingest(repeat('a',64),a);if not (z->>'auto_published')::boolean then raise exception 'Automatic publication';end if;
 a:=a||jsonb_build_object('url','https://example.org/editorial-test-host','title','EDITORIAL DEMO unknown host');z:=public.social_lab_editorial_ingest(repeat('a',64),a);if (z->>'auto_published')::boolean then raise exception 'Host restriction';end if;
 begin perform public.social_lab_editorial_ingest(repeat('b',64),a); exception when insufficient_privilege then denied:=true;end;
 if not denied then raise exception 'Credential check';end if;
 if has_table_privilege('anon','lab.editorial_details','SELECT') then raise exception 'Private translation table';end if;
end $$;
rollback;
