# Edge Function 部署说明（Dashboard 粘贴方式）

本目录包含 `create-member` 函数：管理员代注册成员 / 重置密码。

## 部署步骤

1. **Supabase Dashboard → Edge Functions → Create a new function**
   - 函数名填：`create-member`（必须与此一致，App 内按此名称调用）
   - Region 选东京（Tokyo）
   - 编辑器里粘贴 `index.js` 的全部内容
   - Deploy 部署

2. **无需手动配置环境变量**：Supabase 会自动注入
   `SUPABASE_URL` / `SUPABASE_ANON_KEY` / `SUPABASE_SERVICE_ROLE_KEY`。

3. 部署后建议开启 **Verify JWT**（默认即可，函数内部也会二次校验管理员身份）。

## 实现说明

- 采用**手机号伪邮箱**：`13800000000` → `13800000000@phone.local`
  底层是 Email + Password，**不需要 Phone Provider / 短信服务商**。
- 创建的用户 `email_confirm: true`，登录无需任何验证。

## 调用约定

- `POST /functions/v1/create-member`
- 请求头必须带当前管理员登录的 `Authorization: Bearer <session jwt>`
- body（创建成员）：

```json
{
  "phone": "13800000000",
  "full_name": "张三",
  "department": "打击乐一组",
  "instrument": "小鼓",
  "password": "123456"
}
```

- body（重置密码）：

```json
{
  "action": "reset_password",
  "user_id": "<uuid>",
  "password": "newpass"
}
```

- body（删除成员，级联清理资料/记录/评价/分配 + 存储音频）：

```json
{
  "action": "delete_member",
  "user_id": "<uuid>"
}
```

## 安全

- 函数使用 `SERVICE_ROLE_KEY`，**绝不要**把它放进 App 代码或 `.env`。
- 每次调用都会用调用者的 JWT 校验其 `profiles.role` 是否为 `admin`，非管理员一律 403。
