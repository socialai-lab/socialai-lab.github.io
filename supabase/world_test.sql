-- Disposable integration database only. Never run on a production database.
\set ON_ERROR_STOP on
begin;
insert into lab.news(league,title,source,url,body,mode,rights,published,status) values
 ('NBA','SYNTHETIC China edition','中国新闻网','https://example.com/atlas-china','','metadata','Test only',to_char(now() at time zone 'UTC','YYYY-MM-DD'),'approved'),
 ('NBA','SYNTHETIC US edition','ESPN NBA','https://example.com/atlas-us','','metadata','Test only',to_char(now() at time zone 'UTC','YYYY-MM-DD'),'approved'),
 ('Environment','SYNTHETIC China coverage','Mongabay — China','https://example.com/atlas-china-coverage','','metadata','Test only',to_char(now() at time zone 'UTC','YYYY-MM-DD'),'approved'),
 ('NBA','SYNTHETIC pending','ESPN NBA','https://example.com/atlas-pending','','metadata','Test only',to_char(now() at time zone 'UTC','YYYY-MM-DD'),'pending');
do $$ declare d jsonb; denied boolean:=false; begin
 d:=public.social_lab_world('feed','{"kind":"news","region":"China","category":"Sports","topic":"group:Basketball","topics":["NBA","CBA"]}');
 if not exists(select 1 from jsonb_array_elements(d) x where x->>'url'='https://example.com/atlas-china') or exists(select 1 from jsonb_array_elements(d) x where x->>'url' in ('https://example.com/atlas-us','https://example.com/atlas-pending','https://example.com/atlas-china-coverage')) then raise exception 'China edition filter'; end if;
 d:=public.social_lab_world('today','{"region":"CN"}');
 if not exists(select 1 from jsonb_array_elements(d) x where x->>'url'='https://example.com/atlas-china-coverage') then raise exception 'China coverage filter'; end if;
 d:=public.social_lab_world('feed','{"region":"Global"}');
 if not exists(select 1 from jsonb_array_elements(d) x where x->>'url'='https://example.com/atlas-china-coverage') or exists(select 1 from jsonb_array_elements(d) x where x->>'url'='https://example.com/atlas-pending') then raise exception 'Global edition / moderation'; end if;
 perform set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000999',true);
 begin perform public.social_lab_world('assign_region','{"region":"JP","url":"https://example.com/atlas-us"}'); exception when others then denied:=true; end;
 if not denied then raise exception 'Admin region permission'; end if;
end $$;
rollback;
