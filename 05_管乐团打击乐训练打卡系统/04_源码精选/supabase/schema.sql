-- ============================================================
-- 管乐团打击乐训练打卡系统 · Supabase 初始化脚本
-- 在 Supabase Dashboard → SQL Editor 中整体执行一次即可
-- 注意：先完成表结构与函数，再按注释插入管理员邮箱
-- ============================================================

-- ---------- 1. 管理员邮箱白名单 ----------
create table if not exists public.admin_emails (
  email text primary key
);

-- ---------- 2. 用户资料 ----------
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  full_name text not null default '',
  department text not null default '',
  instrument text not null default '',
  role text not null default 'member' check (role in ('member','admin')),
  created_at timestamptz not null default now()
);

-- ---------- 3. 训练任务库 ----------
create table if not exists public.training_tasks (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  description text not null default '',
  instrument text not null default '',
  difficulty text not null default '',
  exercise_type text not null default '',
  bpm_start int not null default 60,
  bpm_target int not null default 60,
  min_duration_sec int not null default 60,
  created_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now()
);

-- ---------- 4. 训练记录（一次上传 = 一次打卡）----------
create table if not exists public.training_records (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  task_id uuid references public.training_tasks(id) on delete set null,
  audio_path text not null,
  duration_sec int not null default 0,
  created_at timestamptz not null default now()
);

-- ---------- 5. 管理员评价（每条记录仅一条）----------
create table if not exists public.evaluations (
  id uuid primary key default gen_random_uuid(),
  record_id uuid not null references public.training_records(id) on delete cascade,
  admin_id uuid not null references auth.users(id) on delete cascade,
  rating int not null check (rating between 1 and 5),
  comment text not null default '',
  created_at timestamptz not null default now(),
  unique (record_id)
);

-- ---------- 6. 注册触发器：自动建 profile 并按白名单判定角色 ----------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, email, full_name, department, instrument, role)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data->>'full_name', ''),
    coalesce(new.raw_user_meta_data->>'department', ''),
    coalesce(new.raw_user_meta_data->>'instrument', ''),
    case when exists (select 1 from public.admin_emails where email = new.email)
         then 'admin' else 'member' end
  );
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------- 7. 管理员判定辅助函数（security definer 防递归）----------
create or replace function public.is_admin()
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select exists (
    select 1 from public.profiles
    where id = auth.uid() and role = 'admin'
  );
$$;

-- ---------- 8. RLS 策略 ----------
alter table public.admin_emails enable row level security;
alter table public.profiles enable row level security;
alter table public.training_tasks enable row level security;
alter table public.training_records enable row level security;
alter table public.evaluations enable row level security;

-- profiles
create policy "profiles_select_self" on public.profiles
  for select using (auth.uid() = id or public.is_admin());
create policy "profiles_update_self" on public.profiles
  for update using (auth.uid() = id)
  with check (auth.uid() = id);

-- training_tasks：所有登录用户可读，仅管理员可写
create policy "tasks_select_all_auth" on public.training_tasks
  for select using (auth.role() = 'authenticated');
create policy "tasks_admin_write" on public.training_tasks
  for all using (public.is_admin())
  with check (public.is_admin());

-- training_records：本人读写，管理员可读/删
create policy "records_select_self_or_admin" on public.training_records
  for select using (auth.uid() = user_id or public.is_admin());
create policy "records_insert_self" on public.training_records
  for insert with check (auth.uid() = user_id);
create policy "records_update_self" on public.training_records
  for update using (auth.uid() = user_id);
create policy "records_delete_self_or_admin" on public.training_records
  for delete using (auth.uid() = user_id or public.is_admin());

-- evaluations：本人可见自己的评价，管理员可写
create policy "evaluations_select_self_or_admin" on public.evaluations
  for select using (
    public.is_admin() or exists (
      select 1 from public.training_records r
      where r.id = record_id and r.user_id = auth.uid()
    )
  );
create policy "evaluations_admin_write" on public.evaluations
  for all using (public.is_admin())
  with check (public.is_admin());

-- ---------- 9. 存储桶：私有音频 ----------
insert into storage.buckets (id, name, public)
values ('audio', 'audio', false)
on conflict (id) do nothing;

-- 成员只能操作自己目录，管理员可读/删全部
create policy "audio_upload_self" on storage.objects
  for insert with check (
    bucket_id = 'audio'
    and auth.uid()::text = (storage.foldername(name))[1]
  );
create policy "audio_read_self_or_admin" on storage.objects
  for select using (
    bucket_id = 'audio'
    and (auth.uid()::text = (storage.foldername(name))[1] or public.is_admin())
  );
create policy "audio_update_self" on storage.objects
  for update using (
    bucket_id = 'audio'
    and auth.uid()::text = (storage.foldername(name))[1]
  );
create policy "audio_delete_self_or_admin" on storage.objects
  for delete using (
    bucket_id = 'audio'
    and (auth.uid()::text = (storage.foldername(name))[1] or public.is_admin())
  );

-- ---------- 10. 索引 ----------
create index if not exists idx_records_user_time on public.training_records (user_id, created_at desc);
create index if not exists idx_records_task on public.training_records (task_id);
create index if not exists idx_profiles_role on public.profiles (role);

-- ============================================================
-- 初始化管理员（改成你自己的邮箱后取消注释执行一次）
-- ============================================================
-- insert into public.admin_emails (email) values ('admin@example.com');
