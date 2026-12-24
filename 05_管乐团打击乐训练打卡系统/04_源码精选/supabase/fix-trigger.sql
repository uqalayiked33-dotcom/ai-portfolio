-- ============================================================
-- 一键修复：手机号伪邮箱触发器 + 存量账号回填 + 管理员修正
-- 在 Supabase SQL Editor 中【一次性全选执行】
-- 最后一条语句会输出诊断结果，请把结果截图/复制回来
-- ============================================================

-- 0) profiles 增加 phone 列（已存在则跳过）
alter table public.profiles add column if not exists phone text;

-- 1) 手机号标准化函数
create or replace function public.normalize_phone(p text)
returns text
language sql
immutable
as $$
  select '+' || '86' || right(regexp_replace(case when p like '+%' then right(p, length(p)-1) else p end, '\D','','g'), 11)
  where p is not null and btrim(p) <> '';
$$;

-- 2) 重建触发器（幂等）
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

-- 3) 回填存量 @phone.local 账号的手机号
update public.profiles p
set phone = case when p.email like '%@phone.local'
                 then substring(p.email from '^(\d+)@phone\.local$')
                 else coalesce(p.phone, '') end
where p.email like '%@phone.local';

-- 4) 修正管理员
update public.profiles
set phone = '13800000000', role = 'admin'
where email = '13800000000@phone.local';

-- 5) 诊断输出
select 'admin_row' as check_name, email, phone, role from public.profiles where email = '13800000000@phone.local'
union all
select 'trigger_def', '---', '---', pg_get_triggerdef((select oid from pg_trigger where tgname='on_auth_user_created' limit 1));
