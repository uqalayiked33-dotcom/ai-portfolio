-- ============================================================
-- 任务分配迁移（幂等，可重复执行）
-- 1. training_tasks 增加 task_type（free 自由 / directed 定向）
-- 2. 新表 task_assignments（多对多：任务→成员）
-- 3. RLS 与索引
-- ============================================================

-- ---------- 1. 任务类型 ----------
alter table public.training_tasks add column if not exists task_type text not null default 'free';
alter table public.training_tasks drop constraint if exists training_tasks_task_type_check;
alter table public.training_tasks
  add constraint training_tasks_task_type_check check (task_type in ('free', 'directed'));

-- ---------- 2. 任务分配表（多对多）----------
create table if not exists public.task_assignments (
  id uuid primary key default gen_random_uuid(),
  task_id uuid not null references public.training_tasks(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  assigned_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  unique (task_id, user_id)
);

alter table public.task_assignments enable row level security;

-- 成员只能读自己的分配；管理员读写全部
create policy "assignments_select_own_or_admin" on public.task_assignments
  for select using (auth.uid() = user_id or public.is_admin());

create policy "assignments_admin_write" on public.task_assignments
  for all using (public.is_admin())
  with check (public.is_admin());

create index if not exists idx_assignments_user on public.task_assignments (user_id);
create index if not exists idx_assignments_task on public.task_assignments (task_id);
