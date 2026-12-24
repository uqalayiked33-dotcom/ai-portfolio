import { useEffect, useState } from 'react';
import { supabase } from '@/lib/supabase';
import { AppText } from '@/components/ui';
import { AudioPlayerInline } from '@/components/AudioPlayerInline';

/** 将 Supabase 私有存储路径解析为带签名的临时 URL 并播放 */
export function SignedAudioPlayer({
  path,
  durationSec,
}: {
  path: string;
  durationSec?: number;
}) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const resolve = async () => {
      const { data, error } = await supabase.storage.from('audio').createSignedUrl(path, 60);
      if (!cancelled && !error && data) setUrl(data.signedUrl);
    };
    resolve();
    const timer = setTimeout(resolve, 50 * 1000);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [path]);

  if (!url) {
    return <AppText type="tiny" color="#8B8EA6">音频加载中…</AppText>;
  }
  return <AudioPlayerInline url={url} initialDurationSec={durationSec} />;
}
