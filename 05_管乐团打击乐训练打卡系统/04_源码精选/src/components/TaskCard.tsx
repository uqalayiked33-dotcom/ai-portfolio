import { Pressable, StyleSheet, View } from 'react-native';
import type { TrainingTask } from '@/types/db';
import { colors, font, radius, spacing } from '@/theme';
import { formatDurationCn } from '@/lib/utils';
import { AppText, Tag } from '@/components/ui';

export function TaskCard({
  task,
  onPress,
  right,
}: {
  task: TrainingTask;
  onPress?: () => void;
  right?: React.ReactNode;
}) {
  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [styles.card, pressed && { opacity: 0.9 }]}
    >
      <View style={styles.top}>
        <AppText type="subtitle" bold numberOfLines={1} style={{ flex: 1 }}>
          {task.title}
        </AppText>
        {right}
      </View>
      <View style={styles.tags}>
        {task.task_type ? (
          <Tag
            label={task.task_type === 'directed' ? '📌 必练' : '🎯 自由'}
            color={task.task_type === 'directed' ? '#FEF3C7' : '#D1FAE5'}
            textColor={task.task_type === 'directed' ? colors.accent : colors.success}
          />
        ) : null}
        {task.instrument ? <Tag label={task.instrument} /> : null}
        {task.difficulty ? (
          <Tag
            label={task.difficulty}
            color={task.difficulty === '高级' ? '#FEE2E2' : colors.primaryLight}
            textColor={task.difficulty === '高级' ? colors.danger : colors.primary}
          />
        ) : null}
        {task.exercise_type ? <Tag label={task.exercise_type} color="#FFF7ED" textColor={colors.accent} /> : null}
      </View>
      <View style={styles.meta}>
        <AppText type="small" color={colors.textSecondary}>
          BPM {task.bpm_start} → {task.bpm_target}
        </AppText>
        <AppText type="small" color={colors.textSecondary}>
          建议时长 {formatDurationCn(task.min_duration_sec)}
        </AppText>
      </View>
      {task.description ? (
        <AppText type="small" color={colors.textSecondary} numberOfLines={2}>
          {task.description}
        </AppText>
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.card,
    borderRadius: radius.md,
    padding: spacing.lg,
    gap: spacing.sm,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
  },
  top: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  tags: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  meta: { flexDirection: 'row', gap: spacing.lg },
});
