-- ============================================================
-- 修复已有账号资料（在重新执行 phone-auth.sql 之后运行）
-- 背景：之前用旧触发器创建的账号没有手机号/角色，
--       触发器只对新用户生效，故需手动回填存量数据。
-- 用法：SQL Editor 里先重新执行 phone-auth.sql，再执行本文件。
-- ============================================================

-- 1. 回填所有 @phone.local 账号的手机号（从邮箱提取）
update public.profiles p
set phone = case when p.email like '%@phone.local'
                 then substring(p.email from '^(\d+)@phone\.local$')
                 else coalesce(p.phone, '') end
where p.email like '%@phone.local';

-- 2. 修正管理员账号（手机号 + 角色）
update public.profiles
set phone = '13800000000', role = 'admin'
where email = '13800000000@phone.local';

-- 3. 校验
select email, phone, role from public.profiles where email = '13800000000@phone.local';
