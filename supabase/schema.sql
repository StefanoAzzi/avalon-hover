create table public.groups (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 2 and 40),
  code text not null unique default upper(substr(md5(random()::text || clock_timestamp()::text), 1, 8)),
  created_by uuid references auth.users (id) on delete set null default auth.uid(),
  created_at timestamptz not null default now()
);

create table public.group_members (
  group_id uuid not null references public.groups (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  role text not null default 'member' check (role in ('owner', 'member')),
  joined_at timestamptz not null default now(),
  primary key (group_id, user_id)
);

create table public.connections (
  id bigint generated always as identity primary key,
  group_id uuid not null references public.groups (id) on delete cascade,
  zone_a text not null check (char_length(zone_a) between 3 and 60),
  zone_b text not null check (char_length(zone_b) between 3 and 60),
  closes_at timestamptz not null,
  added_by uuid references auth.users (id) on delete set null default auth.uid(),
  added_at timestamptz not null default now(),
  constraint zones_ordered check (zone_a < zone_b),
  constraint closes_in_future check (closes_at > added_at and closes_at <= added_at + interval '25 hours'),
  constraint one_per_pair unique (group_id, zone_a, zone_b)
);

create index connections_group_closes on public.connections (group_id, closes_at);

create function public.is_member(target uuid)
returns boolean
language sql stable security definer set search_path = public
as $$
  select exists (select 1 from public.group_members where group_id = target and user_id = auth.uid());
$$;

create function public.is_owner(target uuid)
returns boolean
language sql stable security definer set search_path = public
as $$
  select exists (select 1 from public.group_members where group_id = target and user_id = auth.uid() and role = 'owner');
$$;

alter table public.groups enable row level security;
alter table public.group_members enable row level security;
alter table public.connections enable row level security;

create policy "members see their groups" on public.groups
  for select to authenticated using (public.is_member(id));

create policy "owners rename their groups" on public.groups
  for update to authenticated using (public.is_owner(id)) with check (public.is_owner(id));

create policy "members see members" on public.group_members
  for select to authenticated using (public.is_member(group_id));

create policy "leave or remove members" on public.group_members
  for delete to authenticated using (user_id = auth.uid() or public.is_owner(group_id));

create policy "members see connections" on public.connections
  for select to authenticated using (public.is_member(group_id));

create policy "own or owner deletes connections" on public.connections
  for delete to authenticated using (added_by = auth.uid() or public.is_owner(group_id));

create view public.active_connections
with (security_invoker = true)
as
  select id, group_id, zone_a, zone_b, closes_at, added_by, added_at
  from public.connections
  where closes_at > now();

create function public.create_group(group_name text)
returns public.groups
language plpgsql security definer set search_path = public
as $$
declare
  created public.groups;
begin
  if auth.uid() is null then
    raise exception 'login required';
  end if;
  if (select count(*) from public.groups where created_by = auth.uid()) >= 5 then
    raise exception 'group limit reached';
  end if;
  insert into public.groups (name, created_by) values (trim(group_name), auth.uid()) returning * into created;
  insert into public.group_members (group_id, user_id, role) values (created.id, auth.uid(), 'owner');
  return created;
end;
$$;

create function public.join_group(group_code text)
returns public.groups
language plpgsql security definer set search_path = public
as $$
declare
  found public.groups;
begin
  if auth.uid() is null then
    raise exception 'login required';
  end if;
  select * into found from public.groups where code = upper(trim(group_code));
  if found.id is null then
    raise exception 'group not found';
  end if;
  insert into public.group_members (group_id, user_id) values (found.id, auth.uid())
  on conflict do nothing;
  return found;
end;
$$;

create function public.save_connection(target uuid, first_zone text, second_zone text, closes timestamptz)
returns public.connections
language plpgsql security definer set search_path = public
as $$
declare
  saved public.connections;
  a text := least(trim(first_zone), trim(second_zone));
  b text := greatest(trim(first_zone), trim(second_zone));
begin
  if not public.is_member(target) then
    raise exception 'not a member of this group';
  end if;
  if a = b then
    raise exception 'a zone cannot connect to itself';
  end if;
  if (select count(*) from public.connections where added_by = auth.uid() and added_at > now() - interval '1 minute') >= 30 then
    raise exception 'too many connections, wait a minute';
  end if;
  insert into public.connections (group_id, zone_a, zone_b, closes_at, added_by, added_at)
  values (target, a, b, closes, auth.uid(), now())
  on conflict (group_id, zone_a, zone_b)
  do update set closes_at = excluded.closes_at, added_by = excluded.added_by, added_at = excluded.added_at
  returning * into saved;
  return saved;
end;
$$;

create function public.delete_expired_connections()
returns integer
language sql security definer set search_path = public
as $$
  with removed as (delete from public.connections where closes_at < now() - interval '10 minutes' returning 1)
  select count(*)::integer from removed;
$$;

revoke all on public.groups, public.group_members, public.connections, public.active_connections from anon;
revoke execute on function public.is_member(uuid), public.is_owner(uuid), public.create_group(text),
  public.join_group(text), public.save_connection(uuid, text, text, timestamptz),
  public.delete_expired_connections() from public, anon;
grant select on public.groups, public.group_members, public.connections, public.active_connections to authenticated;
grant update (name) on public.groups to authenticated;
grant delete on public.group_members, public.connections to authenticated;
grant execute on function public.is_member(uuid), public.is_owner(uuid), public.create_group(text),
  public.join_group(text), public.save_connection(uuid, text, text, timestamptz) to authenticated;

alter publication supabase_realtime add table public.connections;

revoke execute on function public.delete_expired_connections() from authenticated;
revoke insert, update, truncate, references, trigger on public.connections, public.group_members from authenticated;
revoke insert, delete, truncate, references, trigger on public.groups from authenticated;
revoke truncate, references, trigger on public.active_connections from authenticated;
