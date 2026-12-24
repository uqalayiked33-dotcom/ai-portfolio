# 管乐团打击乐训练打卡系统

私人使用的移动端 App（iOS / Android），基于 **React Native + Expo**，后端 **Supabase**。

## 功能

- 邮箱注册 / 登录（管理员由 `admin_emails` 白名单自动识别）
- 训练任务库（管理员维护：标题、乐器、难度、训练类型、起始/目标 BPM、建议时长）
- 练习页：内置节拍器（BPM / 拍号可调）+ 耳机提示 + 录音（最长 20 分钟）
- 上传音频即打卡，日历标记与连续训练天数统计
- 管理员：按成员查看训练记录、在线播放音频、星级 + 文字评价

## 目录

```
src/app/          页面与路由（expo-router）
src/components/   组件（节拍器、录音、播放器、弹窗等）
src/hooks/        useAuth / useTasks / useRecords / useMetronome
src/lib/          supabase 客户端、工具函数
src/theme.ts      主题配色
supabase/         数据库初始化脚本
assets/sounds/    节拍器音效
```

## 快速开始

### 1. 准备后端（Supabase）

见 `supabase/README.md`，关键三步：

1. 在 [supabase.com](https://supabase.com) 创建项目
2. SQL Editor 中执行 `supabase/schema.sql`
3. 把管理员邮箱写入 `admin_emails` 表（脚本末尾有示例 SQL）

> 建议在 Authentication → Providers → Email 中关闭 "Confirm email"，成员注册后即可直接登录。

### 2. 配置环境变量

```bash
cp .env.example .env
```

填入项目 URL 与 anon key：

```
EXPO_PUBLIC_SUPABASE_URL=https://xxxx.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOi...
```

未配置时 App 会显示引导页。

### 3. 运行

```bash
npm install
npm start        # 手机装 Expo Go 后扫码（同一 Wi-Fi）
```

常用命令：`npm run ios` / `npm run android`。

## 主要流程

成员：登录 → 任务库选任务 → 练习页（节拍器 + 录音）→ 试听 → 上传打卡 → 日历查看
管理员：登录 → 任务库增删改 → 训练记录选成员 → 播放评价 → 成员日历总览

## 技术要点

- 音频统一使用 `expo-audio`（录音 / 播放 / 节拍器发声），单条录音上限 20 分钟
- 音频私有存储：`audio/{userId}/xxx.m4a`，播放时生成 60 秒签名 URL
- 打卡判定：上传音频成功即生成 `training_records` 记录
- 权限通过 Supabase RLS 控制（成员读写本人、管理员全量）
