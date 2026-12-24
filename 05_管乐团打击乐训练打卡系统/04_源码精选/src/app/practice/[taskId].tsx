import { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, View } from 'react-native';
import { useLocalSearchParams, useNavigation, useRouter } from 'expo-router';
import { fetchTask } from '@/hooks/useTasks';
import { colors, spacing } from '@/theme';
import type { TrainingTask } from '@/types/db';
import { formatDurationCn } from '@/lib/utils';
import { AppText, Card, LoadingView, Tag } from '@/components/ui';
import { MetronomePanel } from '@/components/MetronomePanel';
import { RecorderPanel } from '@/components/RecorderPanel';

export default function PracticeScreen() {
  const { taskId } = useLocalSearchParams<{ taskId: string }>();
  const router = useRouter();
  const navigation = useNavigation();
  const [task, setTask] = useState<TrainingTask | null>(null);
  const [loading, setLoading] = useState(true);
  // 录音激活状态：录音期间通知节拍器停止，释放音频通道（VIVO/iQOO 兼容）
  const [recordingActive, setRecordingActive] = useState(false);

  useEffect(() => {
    if (taskId) {
      fetchTask(taskId).then((t) => {
        setTask(t);
        setLoading(false);
      });
    }
  }, [taskId]);

  useEffect(() => {
    navigation.setOptions({ title: task?.title ?? '练习' });
  }, [task, navigation]);

  const handleUploaded = (recordId: string) => {
    if (recordId === '__done__') {
      router.back();
      return;
    }
    Alert.alert('上传成功', '打卡已完成，继续加油！', [{ text: '好的' }]);
  };

  if (loading) return <LoadingView />;
  if (!task) {
    return (
      <View style={styles.center}>
        <AppText color={colors.danger}>任务不存在或已被删除</AppText>
      </View>
    );
  }

  return (
    <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.earphoneBanner}>
        <AppText type="small" color="#1D4ED8" bold>
          🎧 建议佩戴耳机监听节拍器，避免节拍声被录入录音
        </AppText>
        <AppText type="tiny" color="#3B82F6">
          （不戴耳机也可以正常练习）
        </AppText>
      </View>

      <Card>
        <AppText type="subtitle" bold>{task.title}</AppText>
        <View style={styles.tags}>
          {task.instrument ? <Tag label={task.instrument} /> : null}
          {task.difficulty ? <Tag label={task.difficulty} color="#FFF7ED" textColor={colors.accent} /> : null}
          {task.exercise_type ? <Tag label={task.exercise_type} /> : null}
        </View>
        <AppText type="small" color={colors.textSecondary}>
          起始 {task.bpm_start} BPM · 目标 {task.bpm_target} BPM · 建议时长 {formatDurationCn(task.min_duration_sec)}
        </AppText>
        {task.description ? (
          <AppText type="small" color={colors.textSecondary}>{task.description}</AppText>
        ) : null}
      </Card>

      <Card>
        <MetronomePanel
          initialBpm={task.bpm_start}
          targetBpm={task.bpm_target}
          shouldStop={recordingActive}
        />
      </Card>

      <Card>
        <RecorderPanel
          taskId={task.id}
          onUploaded={handleUploaded}
          onStartRecording={() => setRecordingActive(true)}
          onStopRecording={() => setRecordingActive(false)}
        />
      </Card>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  earphoneBanner: {
    backgroundColor: '#DBEAFE',
    borderRadius: 12,
    padding: spacing.md,
    gap: 2,
  },
  tags: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
});
