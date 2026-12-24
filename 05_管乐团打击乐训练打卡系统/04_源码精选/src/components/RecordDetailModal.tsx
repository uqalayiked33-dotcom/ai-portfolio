import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { colors, font, radius, spacing } from '@/theme';
import type { RecordWithExtras } from '@/types/db';
import { formatDurationCn, formatTime, localDateStrFromIso } from '@/lib/utils';
import { AppText, Button, Tag } from '@/components/ui';
import { SignedAudioPlayer } from '@/components/SignedAudioPlayer';

export function RecordDetailModal({
  record,
  memberName,
  visible,
  onClose,
  onEvaluate,
}: {
  record: RecordWithExtras | null;
  memberName?: string;
  visible: boolean;
  onClose: () => void;
  onEvaluate?: (record: RecordWithExtras) => void;
}) {
  const ev = record?.evaluation;
  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={styles.overlay} onPress={onClose}>
        <Pressable style={styles.sheet} onPress={() => {}}>
          {record ? (
            <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }}>
              <View style={styles.header}>
                <View style={{ flex: 1 }}>
                  {memberName ? <AppText type="small" color={colors.textSecondary}>{memberName}</AppText> : null}
                  <AppText type="subtitle" bold numberOfLines={1}>{record.task_title ?? '练习'}</AppText>
                </View>
                <Tag
                  label={record.duration_sec > 0 ? `${formatDurationCn(record.duration_sec)}` : '练习记录'}
                  color={colors.primaryLight}
                  textColor={colors.primary}
                />
              </View>
              <AppText type="tiny" color={colors.textSecondary}>
                {localDateStrFromIso(record.created_at)} {formatTime(record.created_at)} · 打卡成功
              </AppText>
              <SignedAudioPlayer path={record.audio_path} durationSec={record.duration_sec} />

              <View style={styles.evalBox}>
                {ev ? (
                  <>
                    <View style={styles.evalHead}>
                      <Text style={styles.stars}>{'★'.repeat(ev.rating)}<Text style={styles.starsOff}>{'★'.repeat(5 - ev.rating)}</Text></Text>
                      <AppText type="tiny" color={colors.textSecondary}>已评价</AppText>
                    </View>
                    {ev.comment ? <AppText type="body">{ev.comment}</AppText> : null}
                  </>
                ) : (
                  <AppText type="small" color={colors.textSecondary}>暂无评价</AppText>
                )}
              </View>

              {onEvaluate ? (
                <Button
                  title={ev ? '修改评价' : '写评价'}
                  onPress={() => onEvaluate(record)}
                  variant={ev ? 'outline' : 'primary'}
                />
              ) : null}
            </ScrollView>
          ) : null}
          <Button title="关闭" variant="ghost" onPress={onClose} style={{ marginTop: spacing.sm }} />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)', justifyContent: 'flex-end' },
  sheet: {
    backgroundColor: colors.card,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: spacing.xl,
    maxHeight: '88%',
    gap: spacing.xs,
  },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  evalBox: {
    backgroundColor: colors.bg,
    borderRadius: radius.md,
    padding: spacing.md,
    gap: spacing.sm,
  },
  evalHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  stars: { color: '#F5B301', fontSize: 18, fontWeight: '700' },
  starsOff: { color: colors.border },
});
