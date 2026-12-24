alter table public.group_members add column discord_name text;

create table public.join_requests (
  group_id uuid not null references public.groups (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  discord_name text not null,
  requested_at timestamptz not null default now(),
  primary key (group_id, user_id)
);

alter table public.join_requests enable row level security;

create policy "owners and requesters see requests" on public.join_requests
  for select to authenticated using (public.is_owner(group_id) or user_id = (select auth.uid()));

create function public.discord_name()
returns text
language sql stable set search_path = public
as $$
  select coalesce(
    nullif(auth.jwt() -> 'user_metadata' -> 'custom_claims' ->> 'global_name', ''),
    nullif(auth.jwt() -> 'user_metadata' ->> 'full_name', ''),
    nullif(auth.jwt() -> 'user_metadata' ->> 'name', ''),
    'discord'
  );
$$;

create function public.require_discord()
returns void
language plpgsql stable set search_path = public
as $$
begin
  if auth.uid() is null
     or coalesce((auth.jwt() ->> 'is_anonymous')::boolean, false)
     or coalesce(auth.jwt() -> 'app_metadata' ->> 'provider', '') <> 'discord' then
    raise exception 'discord login required';
  end if;
end;
$$;

create or replace function public.create_group(group_name text)
returns public.groups
language plpgsql security definer set search_path = public
as $$
declare
  created public.groups;
begin
  perform public.require_discord();
  if (select count(*) from public.groups where created_by = auth.uid()) >= 5 then
    raise exception 'group limit reached';
  end if;
  insert into public.groups (name, created_by) values (trim(group_name), auth.uid()) returning * into created;
  insert into public.group_members (group_id, user_id, role, discord_name)
  values (created.id, auth.uid(), 'owner', public.discord_name());
  return created;
end;
$$;

drop function public.join_group(text);

create function public.join_group(group_code text)
returns jsonb
language plpgsql security definer set search_path = public
as $$
declare
  found public.groups;
begin
  perform public.require_discord();
  select * into found from public.groups where code = upper(trim(group_code));
  if found.id is null then
    raise exception 'group not found';
  end if;
  if public.is_member(found.id) then
    return jsonb_build_object('id', found.id, 'code', found.code, 'name', found.name, 'status', 'approved');
  end if;
  if (select count(*) from public.join_requests where user_id = auth.uid()) >= 10 then
    raise exception 'too many pending requests';
  end if;
  insert into public.join_requests (group_id, user_id, discord_name)
  values (found.id, auth.uid(), public.discord_name())
  on conflict (group_id, user_id) do update set discord_name = excluded.discord_name;
  return jsonb_build_object('id', found.id, 'code', found.code, 'name', found.name, 'status', 'pending');
end;
$$;

create function public.group_status(target uuid)
returns text
language sql stable security definer set search_path = public
as $$
  select case
    when public.is_member(target) then 'approved'
    when exists (select 1 from public.join_requests where group_id = target and user_id = auth.uid()) then 'pending'
    else 'none'
  end;
$$;

create function public.answer_request(target uuid, requester uuid, accept boolean)
returns void
language plpgsql security definer set search_path = public
as $$
declare
  request public.join_requests;
begin
  if not public.is_owner(target) then
    raise exception 'only the group owner can answer requests';
  end if;
  delete from public.join_requests where group_id = target and user_id = requester returning * into request;
  if request.user_id is null then
    raise exception 'request not found';
  end if;
  if accept then
    insert into public.group_members (group_id, user_id, discord_name)
    values (target, requester, request.discord_name)
    on conflict do nothing;
  end if;
end;
$$;

revoke all on public.join_requests from anon, authenticated;
grant select on public.join_requests to authenticated;
revoke execute on function public.discord_name(), public.require_discord(), public.join_group(text),
  public.group_status(uuid), public.answer_request(uuid, uuid, boolean) from public, anon;
grant execute on function public.join_group(text), public.group_status(uuid),
  public.answer_request(uuid, uuid, boolean), public.discord_name(), public.require_discord() to authenticated;
