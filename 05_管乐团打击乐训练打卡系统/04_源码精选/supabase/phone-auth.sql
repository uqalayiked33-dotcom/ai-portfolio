-- ============================================================
-- 手机号登录迁移（幂等，可重复执行）
-- 方案：手机号 → 伪邮箱（13800000000 → 13800000000@phone.local）
--       底层走 Supabase Email + Password，无需 SMS / Phone Provider
-- 1. profiles 增加 phone 列
-- 2. 管理员手机号白名单 admin_phones
-- 3. 更新注册触发器（从伪邮箱/元数据提取手机号 + 双白名单定角色）
-- 4. 种子：管理员手机号
-- ============================================================

-- ---------- 1. profiles 增加 phone ----------
alter table public.profiles add column if not exists phone text;

-- ---------- 2. 管理员手机号白名单 ----------
create table if not exists public.admin_phones (
  phone text primary key
);
alter table public.admin_phones enable row level security;

-- ---------- 3. 手机号标准化：统一为 +86 开头 E.164 ----------
create or replace function public.normalize_phone(p text)
returns text
language sql
immutable
as $$
  select '+' || '86' || right(regexp_replace(case when p like '+%' then right(p, length(p)-1) else p end, '\D','','g'), 11)
  where p is not null and btrim(p) <> '';
$$;

-- ---------- 4. 更新注册触发器 ----------
drop trigger if exists on_auth_user_created on auth.users;
drop function if exists public.handle_new_user();

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
  meta_phone text;
  derived_phone text;
  digits text;
begin
  -- 手机号提取顺序：auth.users.phone > user_metadata.phone > 伪邮箱
  derived_phone := nullif(regexp_replace(coalesce(new.phone, ''), '\D', '', 'g'), '');
  if derived_phone is null then
    meta_phone := nullif(new.raw_user_meta_data->>'phone', '');
    derived_phone := nullif(regexp_replace(coalesce(meta_phone, ''), '\D', '', 'g'), '');
  end if;
  if derived_phone is null and new.email like '%@phone.local' then
    derived_phone := substring(new.email from '^(\d+)@phone\.local$');
  end if;

  digits := case when left(derived_phone, 2) = '86' and length(derived_phone) = 13
                 then right(derived_phone, 11) else derived_phone end;

  insert into public.profiles (id, email, phone, full_name, department, instrument, role)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(digits, ''),
    coalesce(new.raw_user_meta_data->>'full_name', ''),
    coalesce(new.raw_user_meta_data->>'department', ''),
    coalesce(new.raw_user_meta_data->>'instrument', ''),
    case
      when exists (select 1 from public.admin_emails where email = new.email)
        or (digits is not null and exists (
              select 1 from public.admin_phones p
              where p.phone in (digits, public.normalize_phone(digits))
            ))
      then 'admin' else 'member' end
  );
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------- 5. 种子：管理员手机号（原始数字 + E.164 两种写法）----------
insert into public.admin_phones (phone) values ('13800000000'), ('+8613800000000')
on conflict (phone) do nothing;

-- ============================================================
-- 说明
-- ============================================================
-- 管理员账号创建：Dashboard → Authentication → Users → Add user
--   邮箱填 13800000000@phone.local（触发触发器 → 自动提取手机号 → role='admin'）
--   或由现管理员用 Edge Function create-member 创建。
-- 本方案不启用 Phone Provider，无需配置短信服务商。

