-- Local stand-in for Supabase Auth, for tests only.
create schema if not exists auth;
create table if not exists auth.users(id uuid primary key default gen_random_uuid(), email text unique not null, password text not null);
create or replace function auth.uid() returns uuid language sql stable as $$
  select nullif(nullif(current_setting('request.jwt.claims', true), '')::json->>'sub', '')::uuid
$$;
grant usage on schema auth to anon, authenticated;

-- stand-in for pg_net: requests are recorded, tests write the answers
create schema if not exists net;
create table if not exists net._http_response(id bigint primary key, status_code integer, content text);
create table if not exists net.requests(id bigserial primary key, url text);
create or replace function net.http_get(url text) returns bigint language sql as $$ insert into net.requests(url) values (url) returning id $$;

-- stand-in for the storage service's own tables
create schema if not exists storage;
create table if not exists storage.buckets(id text primary key, name text, public boolean, file_size_limit bigint, allowed_mime_types text[]);
create table if not exists storage.objects(id uuid primary key default gen_random_uuid(), bucket_id text references storage.buckets(id),
  name text, owner uuid, metadata jsonb, created_at timestamptz default now(), data bytea, unique (bucket_id, name));
alter table storage.objects enable row level security;
grant usage on schema storage to anon, authenticated, service_role;
grant select, insert, update, delete on storage.objects to anon, authenticated, service_role;
alter role service_role bypassrls;
