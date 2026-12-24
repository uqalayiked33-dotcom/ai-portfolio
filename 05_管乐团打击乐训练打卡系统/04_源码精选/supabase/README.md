# Supabase 后端初始化

## 一次性步骤

### 1. 建表 + RLS

打开 **SQL Editor**，依次执行（均可重复执行）：

1. `schema.sql` —— 核心表、触发器、RLS、存储策略
2. `phone-auth.sql` —— 手机号登录迁移（profiles.phone、管理员手机号白名单、触发器更新，已含管理员手机号种子）
3. `task-assignments.sql` —— 任务分配（task_type 自由/定向 + task_assignments 分配表）

### 2. 管理员白名单

`phone-auth.sql` 已把 `13800000000` 写入 `admin_phones`。
用该手机号创建账号的 user 会自动成为管理员。

### 3. 创建管理员账号

`Dashboard → Authentication → Users → Add user`
邮箱填 **`13800000000@phone.local`** + 密码 → 创建（触发器自动提取手机号 → `role='admin'`）。

> 采用「手机号伪邮箱」方案：`13800000000` → `13800000000@phone.local`
> 底层是 Email + Password，**不需要开启 Phone Provider，也不需要短信服务商**。

### 4. 部署 Edge Function

见 `supabase/edge-functions/README.md`（Dashboard 粘贴 `create-member/index.js`）。

### 5. 创建存储桶 + 存储策略

- `Dashboard → Storage → New bucket`：Name `audio`，**Public 关闭**
- 在 SQL Editor 执行 `storage-fix.sql`（补 storage.objects 策略；若第 1 步已成功则重复执行无副作用）

## 环境变量

项目根目录 `.env`：

```
EXPO_PUBLIC_SUPABASE_URL=https://jpcbijoqqqojkzipfcyv.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=sb_publishable_xxx
```

## 账号体系

- 登录：**手机号 + 密码**（App 不提供自助注册）
- 成员账号由管理员在 App「成员管理」中代注册（调 Edge Function，免短信）
- 管理员身份：手机号在 `admin_phones` 或邮箱在 `admin_emails` 白名单
- 密码遗忘：管理员在「成员管理」重置

## 开发提示

- 邮箱登录仍可后端使用，仅用于调试，App 界面不提供。
