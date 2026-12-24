import { useCallback, useEffect, useRef, useState } from 'react';
import { Alert, Pressable, StyleSheet, Text, View } from 'react-native';
import {
  AudioModule,
  AudioQuality,
  IOSOutputFormat,
  RecordingPresets,
  setAudioModeAsync,
  useAudioRecorder,
  useAudioRecorderState,
} from 'expo-audio';
import type { RecordingOptions } from 'expo-audio';
import { File } from 'expo-file-system';
import { supabase } from '@/lib/supabase';
import { useAuthStore } from '@/store/auth';
import { colors, font, radius, spacing } from '@/theme';
import { formatDuration, safeError } from '@/lib/utils';
import { AppText, Button, Tag } from '@/components/ui';
import { AudioPlayerInline } from '@/components/AudioPlayerInline';

const MAX_REC_SEC = 20 * 60;

const REC_PRESET: RecordingOptions = {
  ...RecordingPresets.HIGH_QUALITY,
  numberOfChannels: 1,
  bitRate: 64000,
  ios: {
    ...RecordingPresets.HIGH_QUALITY.ios,
    outputFormat: IOSOutputFormat.MPEG4AAC,
    audioQuality: AudioQuality.MAX,
  },
};

type Phase = 'idle' | 'recording' | 'preview' | 'uploading' | 'done';

export function RecorderPanel({
  taskId,
  onUploaded,
  onStartRecording,
  onStopRecording,
}: {
  taskId: string | null;
  onUploaded?: (recordId: string) => void;
  onStartRecording?: () => void;
  onStopRecording?: () => void;
}) {
  const recorder = useAudioRecorder(REC_PRESET);
  const state = useAudioRecorderState(recorder);

  const user = useAuthStore((s) => s.session?.user);
  const [phase, setPhase] = useState<Phase>('idle');
  const [recordingUri, setRecordingUri] = useState<string | null>(null);
  const [durationSec, setDurationSec] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [earphoneConfirmed, setEarphoneConfirmed] = useState(false);
  const finalizedRef = useRef(false);
  const startedAtRef = useRef(0);

  // 计时器（录音期间每 0.5s 刷新）
  useEffect(() => {
    if (phase !== 'recording') return;
    const id = setInterval(() => {
      setElapsed(Math.round(state.durationMillis / 1000));
    }, 500);
    return () => clearInterval(id);
  }, [phase, state.durationMillis]);

  const finalize = useCallback(async () => {
    if (finalizedRef.current) return;
    finalizedRef.current = true;
    try {
      const uri = recorder.uri;
      const sec = Math.max(1, Math.round((state.durationMillis ?? 0) / 1000));
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      if (!uri) {
        setPhase('idle');
        setError('录音文件获取失败，请重试');
        onStopRecording?.();
        return;
      }
      if (Date.now() - startedAtRef.current < 1500 && sec <= 1) {
        setPhase('idle');
        setError('录音启动失败，请重试（检查麦克风权限或耳机占用）');
        onStopRecording?.();
        return;
      }
      setRecordingUri(uri);
      setDurationSec(sec);
      setPhase('preview');
    } catch (e) {
      setPhase('idle');
      setError(safeError(e));
      onStopRecording?.();
    }
  }, [recorder, state.durationMillis, onStopRecording]);

  // 录音结束（手动停止或 20 分钟自动停止）时才 finalize
  useEffect(() => {
    if (phase === 'recording' && !state.isRecording && Date.now() - startedAtRef.current > 800) {
      finalize();
    }
  }, [phase, state.isRecording, finalize]);

  // 卸载清理
  useEffect(() => {
    return () => {
      setAudioModeAsync({ allowsRecording: false }).catch(() => {});
    };
  }, []);

  const doStart = async () => {
    setError(null);
    try {
      const perm = await AudioModule.requestRecordingPermissionsAsync();
      if (!perm.granted) {
        setError('未获得麦克风权限，请在系统设置中允许后重试。');
        return;
      }
      // 通知外部停止节拍器等占用音频通道的组件
      // VIVO/iQOO 等设备严格要求音频通道独占，即使播放器只是空闲也会阻止录音
      onStartRecording?.();
      // 等待节拍器停止并释放音频焦点（React 重渲染 + useEffect 清理 setInterval 需要时间）
      await new Promise((r) => setTimeout(r, 150));
      // 设置独占音频模式，确保录音器拿到唯一音频焦点
      await setAudioModeAsync({
        allowsRecording: true,
        playsInSilentMode: true,
        interruptionMode: 'doNotMix',
      });
      finalizedRef.current = false;
      startedAtRef.current = Date.now();
      await recorder.prepareToRecordAsync();
      // 部分安卓设备（尤其 VIVO/iQOO）底层硬件需要额外时间完成音频通道切换
      // 不加延迟可能导致 record() 调用后立即被系统终止
      await new Promise((r) => setTimeout(r, 300));
      recorder.record({ forDuration: MAX_REC_SEC });
      setElapsed(0);
      setPhase('recording');
    } catch (e) {
      onStopRecording?.();
      setError(safeError(e));
    }
  };

  const startPressed = () => {
    if (!earphoneConfirmed) {
      Alert.alert(
        '耳机提示',
        '🎧 建议佩戴耳机监听节拍器，避免节拍声被录入录音。\n\n（不戴耳机也可以正常练习）',
        [{ text: '我知道了', onPress: () => { setEarphoneConfirmed(true); doStart(); } }],
      );
      return;
    }
    doStart();
  };

  const stopPressed = () => {
    if (recorder.isRecording) {
      recorder.stop().catch((e) => setError(safeError(e)));
    }
  };

  const discard = () => {
    setRecordingUri(null);
    setDurationSec(0);
    setPhase('idle');
    onStopRecording?.();
  };

  const upload = async () => {
    if (!recordingUri || !user) return;
    setPhase('uploading');
    setError(null);
    try {
      const file = new File(recordingUri);
      const bytes = new Uint8Array(await file.arrayBuffer());
      const ext = (recordingUri.split('.').pop() || 'm4a').toLowerCase();
      const path = `${user.id}/${Date.now()}.${ext}`;
      const { error: upErr } = await supabase.storage
        .from('audio')
        .upload(path, bytes, { contentType: 'audio/mp4', upsert: false });
      if (upErr) throw upErr;

      const { data, error: insErr } = await supabase
        .from('training_records')
        .insert({
          user_id: user.id,
          task_id: taskId,
          audio_path: path,
          duration_sec: durationSec,
        })
        .select('id')
        .single();
      if (insErr) throw insErr;

      setPhase('done');
      onUploaded?.(data.id);
    } catch (e) {
      setPhase('preview');
      setError('上传失败：' + safeError(e));
    }
  };

  if (phase === 'done') {
    return (
      <View style={styles.doneCard}>
        <AppText type="title">🎉 打卡成功</AppText>
        <AppText color={colors.textSecondary} style={{ textAlign: 'center' }}>
          本次录音已上传，已计入今日训练打卡。
        </AppText>
        <Button title="完成" onPress={() => onUploaded?.('__done__')} />
      </View>
    );
  }

  return (
    <View style={styles.wrap}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>录音打卡</Text>
        <Tag
          label={phase === 'recording' ? '● 录音中' : '未录音'}
          color={phase === 'recording' ? '#D1FAE5' : colors.primaryLight}
          textColor={phase === 'recording' ? colors.success : colors.primary}
        />
      </View>

      {phase === 'recording' ? (
        <View style={styles.recordingBox}>
          <Text style={styles.timer}>{formatDuration(elapsed)}</Text>
          <Text style={styles.maxHint}>最长 20 分钟</Text>
          <Pressable style={styles.stopBtn} onPress={stopPressed}>
            <Text style={styles.stopBtnText}>■ 停止录音</Text>
          </Pressable>
        </View>
      ) : phase === 'preview' || phase === 'uploading' ? (
        <View style={styles.previewBox}>
          <AppText type="small" color={colors.textSecondary}>试听录音（{formatDuration(durationSec)}）</AppText>
          {recordingUri ? <AudioPlayerInline url={recordingUri} initialDurationSec={durationSec} /> : null}
          <View style={styles.row}>
            <Button
              title="放弃"
              variant="outline"
              onPress={discard}
              disabled={phase === 'uploading'}
              style={{ flex: 1 }}
            />
            <Button
              title={phase === 'uploading' ? '上传中…' : '上传打卡'}
              onPress={upload}
              loading={phase === 'uploading'}
              style={{ flex: 1 }}
            />
          </View>
        </View>
      ) : (
        <View style={styles.idleBox}>
          <Text style={styles.idleIcon}>🎙️</Text>
          <AppText color={colors.textSecondary} style={{ textAlign: 'center' }}>
            点击开始录音练习{'\n'}时长达到要求后停止并上传，即完成打卡
          </AppText>
          <Button title="开始录音" onPress={startPressed} style={{ alignSelf: 'stretch' }} />
        </View>
      )}

      {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: spacing.md },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  headerTitle: { fontSize: font.subtitle, fontWeight: '700' },
  recordingBox: {
    backgroundColor: '#FEF2F2',
    borderRadius: radius.md,
    padding: spacing.xl,
    alignItems: 'center',
    gap: spacing.sm,
  },
  timer: { fontSize: 44, fontWeight: '800', color: colors.danger, fontVariant: ['tabular-nums'] },
  maxHint: { fontSize: font.tiny, color: colors.textSecondary },
  stopBtn: {
    marginTop: spacing.sm,
    backgroundColor: colors.danger,
    borderRadius: radius.md,
    paddingVertical: 14,
    paddingHorizontal: spacing.xxl,
  },
  stopBtnText: { color: colors.white, fontWeight: '700', fontSize: font.body },
  previewBox: { gap: spacing.md },
  row: { flexDirection: 'row', gap: spacing.md },
  idleBox: { alignItems: 'center', gap: spacing.md, paddingVertical: spacing.sm },
  idleIcon: { fontSize: 40 },
  doneCard: {
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: '#D1FAE5',
    borderRadius: radius.md,
    padding: spacing.xl,
  },
});
