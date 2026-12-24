-- ============================================================
-- 存储修复脚本（幂等，可重复执行）
-- 用途：audio 存储桶 + storage.objects 4 条 RLS 策略
--
-- 前提：若下方 insert 创建 bucket 报错（部分新版项目禁止 SQL 建桶），
--       请改在 Dashboard → Storage → New bucket 手动创建：
--       Name: audio   |   Public: 关闭
--       创建后再执行本脚本（策略部分不受影响，可独立执行）。
-- ============================================================

-- 1. 尝试用 SQL 创建私有存储桶（已存在则跳过）
insert into storage.buckets (id, name, public)
values ('audio', 'audio', false)
on conflict (id) do nothing;

-- 2. storage.objects 策略（幂等：先删后建）
drop policy if exists "audio_upload_self" on storage.objects;
create policy "audio_upload_self" on storage.objects
  for insert
  with check (
    bucket_id = 'audio'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

drop policy if exists "audio_read_self_or_admin" on storage.objects;
create policy "audio_read_self_or_admin" on storage.objects
  for select
  using (
    bucket_id = 'audio'
    and (auth.uid()::text = (storage.foldername(name))[1] or public.is_admin())
  );

drop policy if exists "audio_update_self" on storage.objects;
create policy "audio_update_self" on storage.objects
  for update
  using (
    bucket_id = 'audio'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

drop policy if exists "audio_delete_self_or_admin" on storage.objects;
create policy "audio_delete_self_or_admin" on storage.objects
  for delete
  using (
    bucket_id = 'audio'
    and (auth.uid()::text = (storage.foldername(name))[1] or public.is_admin())
  );
