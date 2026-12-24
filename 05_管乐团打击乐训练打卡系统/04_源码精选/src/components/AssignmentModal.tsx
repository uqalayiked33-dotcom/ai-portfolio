import { useEffect, useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, radius, spacing } from '@/theme';
import { AppText, Button } from '@/components/ui';

export type AssignmentOption = { id: string; label: string; sub?: string };

export function AssignmentModal({
  visible,
  title,
  options,
  current,
  onCancel,
  onSave,
  saving,
}: {
  visible: boolean;
  title: string;
  options: AssignmentOption[];
  current: string[];
  onCancel: () => void;
  onSave: (selected: string[]) => void;
  saving?: boolean;
}) {
  const [selected, setSelected] = useState<string[]>(current);

  useEffect(() => {
    if (visible) setSelected(current);
  }, [visible, current]);

  const toggle = (id: string) =>
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onCancel}>
      <View style={styles.overlay}>
        <View style={styles.sheet}>
          <AppText type="subtitle" bold>{title}</AppText>
          {options.length === 0 ? (
            <AppText type="small" color={colors.textSecondary}>暂无可选项</AppText>
          ) : (
            <ScrollView style={styles.list} showsVerticalScrollIndicator={false}>
              {options.map((opt) => {
                const on = selected.includes(opt.id);
                return (
                  <Pressable key={opt.id} onPress={() => toggle(opt.id)} style={styles.row}>
                    <View style={[styles.checkbox, on && styles.checkboxOn]}>
                      {on ? <Text style={styles.checkMark}>✓</Text> : null}
                    </View>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.label} numberOfLines={1}>{opt.label}</Text>
                      {opt.sub ? (
                        <Text style={styles.sub} numberOfLines={1}>{opt.sub}</Text>
                      ) : null}
                    </View>
                  </Pressable>
                );
              })}
            </ScrollView>
          )}
          <View style={styles.footer}>
            <Button title="取消" variant="outline" onPress={onCancel} style={{ flex: 1 }} disabled={saving} />
            <Button title={`保存（${selected.length}）`} onPress={() => onSave(selected)} loading={saving} style={{ flex: 1 }} />
          </View>
        </View>
      </View>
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
    maxHeight: '82%',
  },
  list: { maxHeight: 420 },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingVertical: spacing.sm },
  checkbox: {
    width: 24,
    height: 24,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.white,
  },
  checkboxOn: { backgroundColor: colors.primary, borderColor: colors.primary },
  checkMark: { color: colors.white, fontSize: 14, fontWeight: '800' },
  label: { fontSize: font.body, color: colors.text, fontWeight: '600' },
  sub: { fontSize: font.tiny, color: colors.textSecondary },
  footer: { flexDirection: 'row', gap: spacing.md, marginTop: spacing.xs },
});
