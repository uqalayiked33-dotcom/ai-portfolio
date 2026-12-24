import { useEffect, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { supabase } from '@/lib/supabase';
import { useAuthStore } from '@/store/auth';
import { colors, font, radius, spacing } from '@/theme';
import { safeError } from '@/lib/utils';
import type { Evaluation } from '@/types/db';
import { AppText, Button, Field } from '@/components/ui';

export function EvaluationModal({
  recordId,
  existing,
  visible,
  onClose,
  onSaved,
}: {
  recordId: string;
  existing: Evaluation | null;
  visible: boolean;
  onClose: () => void;
  onSaved: () => void;
}) {
  const admin = useAuthStore((s) => s.session?.user);
  const [rating, setRating] = useState(existing?.rating ?? 0);
  const [comment, setComment] = useState(existing?.comment ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!visible) return;
    setRating(existing?.rating ?? 0);
    setComment(existing?.comment ?? '');
    setError(null);
  }, [visible, existing]);

  const save = async () => {
    if (!admin || rating < 1) {
      setError('请选择评分');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const { error: e } = await supabase.from('evaluations').upsert(
        {
          record_id: recordId,
          admin_id: admin.id,
          rating,
          comment,
        },
        { onConflict: 'record_id' },
      );
      if (e) throw e;
      onSaved();
    } catch (e) {
      setError(safeError(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.overlay} onPress={onClose}>
        <Pressable style={styles.sheet} onPress={() => {}}>
          <AppText type="subtitle" bold>评价</AppText>
          <View style={styles.stars}>
            {[1, 2, 3, 4, 5].map((n) => (
              <Pressable key={n} onPress={() => setRating(n)} hitSlop={8}>
                <Text style={[styles.star, n <= rating && styles.starOn]}>★</Text>
              </Pressable>
            ))}
            <AppText type="small" color={colors.textSecondary} style={{ marginLeft: spacing.sm }}>
              {rating > 0 ? `${rating} 分` : '点星评分'}
            </AppText>
          </View>
          <Field
            label="评语"
            value={comment}
            onChangeText={setComment}
            placeholder="节奏、力度、稳定度等反馈（可选）"
            multiline
          />
          {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
          <View style={styles.footer}>
            <Button title="取消" variant="outline" onPress={onClose} style={{ flex: 1 }} disabled={saving} />
            <Button title="保存评价" onPress={save} loading={saving} style={{ flex: 1 }} />
          </View>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)', justifyContent: 'center', padding: spacing.xl },
  sheet: {
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    padding: spacing.xl,
    gap: spacing.md,
  },
  stars: { flexDirection: 'row', alignItems: 'center' },
  star: { fontSize: 34, color: colors.border, marginRight: spacing.xs },
  starOn: { color: '#F5B301' },
  footer: { flexDirection: 'row', gap: spacing.md, marginTop: spacing.xs },
});
