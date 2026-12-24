import { useEffect, useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import type { Profile, TaskFormValues, TrainingTask } from '@/types/db';
import { colors, font, radius, spacing } from '@/theme';
import { AppText, Button, Field, Tag } from '@/components/ui';

const INSTRUMENTS = ['小鼓', '大鼓', '叉钹', '军鼓', '定音鼓', '马林巴', '通通鼓', '其它'];
const DIFFICULTIES = ['入门', '初级', '中级', '高级'];

export function TaskFormModal({
  visible,
  initial,
  members,
  assignments,
  onCancel,
  onSave,
  saving,
}: {
  visible: boolean;
  initial?: TrainingTask | null;
  members: Profile[];
  assignments: string[];
  onCancel: () => void;
  onSave: (values: TaskFormValues) => void;
  saving?: boolean;
}) {
  const [form, setForm] = useState<TaskFormValues>(defaultValues());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!visible) return;
    setForm(
      initial
        ? {
            title: initial.title,
            description: initial.description,
            instrument: initial.instrument,
            difficulty: initial.difficulty,
            exercise_type: initial.exercise_type,
            bpm_start: initial.bpm_start,
            bpm_target: initial.bpm_target,
            min_duration_sec: initial.min_duration_sec,
            task_type: initial.task_type,
            assigned_member_ids: assignments,
          }
        : { ...defaultValues(), assigned_member_ids: [] },
    );
    setError(null);
  }, [visible, initial, assignments]);

  const set = <K extends keyof TaskFormValues>(k: K, v: TaskFormValues[K]) =>
    setForm((f) => ({ ...f, [k]: v }));

  const toggleMember = (id: string) => {
    const cur = form.assigned_member_ids;
    set('assigned_member_ids', cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]);
  };

  const save = () => {
    setError(null);
    if (!form.title.trim()) {
      setError('请填写标题');
      return;
    }
    if (form.task_type === 'directed' && form.assigned_member_ids.length === 0) {
      setError('定向任务至少选择 1 名成员');
      return;
    }
    onSave({
      ...form,
      bpm_start: Math.max(20, Number(form.bpm_start) || 60),
      bpm_target: Math.max(20, Number(form.bpm_target) || 60),
      min_duration_sec: Math.max(10, Number(form.min_duration_sec) || 60),
    });
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onCancel}>
      <KeyboardAvoidingView
        style={styles.overlay}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <View style={styles.sheet}>
          <AppText type="subtitle" bold>
            {initial ? '编辑任务' : '新建任务'}
          </AppText>
          <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
            <View style={styles.form}>
              <Field label="标题 *" value={form.title} onChangeText={(t) => set('title', t)} placeholder="如：小军鼓基础滚奏" />
              <Field
                label="说明"
                value={form.description}
                onChangeText={(t) => set('description', t)}
                placeholder="练习要点（可选）"
                multiline
              />

              <View style={styles.block}>
                <AppText type="small" color={colors.textSecondary}>发布类型</AppText>
                <View style={styles.chips}>
                  <Pressable onPress={() => set('task_type', 'free')} style={[styles.chip, form.task_type === 'free' && styles.chipActive]}>
                    <Text style={[styles.chipText, form.task_type === 'free' && styles.chipTextActive]}>🎯 自由任务</Text>
                  </Pressable>
                  <Pressable onPress={() => set('task_type', 'directed')} style={[styles.chip, form.task_type === 'directed' && styles.chipActive]}>
                    <Text style={[styles.chipText, form.task_type === 'directed' && styles.chipTextActive]}>📌 定向任务</Text>
                  </Pressable>
                </View>
                <AppText type="tiny" color={colors.textSecondary}>
                  {form.task_type === 'free'
                    ? '进入全员可见的“自由练习”库'
                    : '仅分配给所选成员，出现在他们“必练任务”列表'}
                </AppText>
              </View>

              {form.task_type === 'directed' ? (
                <View style={styles.block}>
                  <AppText type="small" color={colors.textSecondary}>分配给成员 *</AppText>
                  {members.length === 0 ? (
                    <AppText type="tiny" color={colors.danger}>还没有成员，请先在「成员」页添加</AppText>
                  ) : (
                    members.map((m) => {
                      const on = form.assigned_member_ids.includes(m.id);
                      return (
                        <Pressable key={m.id} onPress={() => toggleMember(m.id)} style={styles.memberRow}>
                          <View style={[styles.checkbox, on && styles.checkboxOn]}>
                            {on ? <Text style={styles.checkMark}>✓</Text> : null}
                          </View>
                          <Text style={styles.memberName} numberOfLines={1}>
                            {m.full_name || m.phone || m.email}
                          </Text>
                          <Tag label={m.department || '成员'} color={colors.primaryLight} textColor={colors.primary} />
                        </Pressable>
                      );
                    })
                  )}
                </View>
              ) : null}

              <View style={styles.block}>
                <AppText type="small" color={colors.textSecondary}>乐器</AppText>
                <View style={styles.chips}>
                  {INSTRUMENTS.map((v) => (
                    <Pressable key={v} onPress={() => set('instrument', v)} style={[styles.chip, form.instrument === v && styles.chipActive]}>
                      <Text style={[styles.chipText, form.instrument === v && styles.chipTextActive]}>{v}</Text>
                    </Pressable>
                  ))}
                </View>
              </View>
              <View style={styles.block}>
                <AppText type="small" color={colors.textSecondary}>难度</AppText>
                <View style={styles.chips}>
                  {DIFFICULTIES.map((v) => (
                    <Pressable key={v} onPress={() => set('difficulty', v)} style={[styles.chip, form.difficulty === v && styles.chipActive]}>
                      <Text style={[styles.chipText, form.difficulty === v && styles.chipTextActive]}>{v}</Text>
                    </Pressable>
                  ))}
                </View>
              </View>
              <Field label="训练类型" value={form.exercise_type} onChangeText={(t) => set('exercise_type', t)} placeholder="如：滚奏 / 复合跳 / 节奏型" />
              <View style={styles.row}>
                <Field label="起始 BPM" value={String(form.bpm_start)} onChangeText={(t) => set('bpm_start', Number(t))} keyboardType="number-pad" style={{ flex: 1 }} />
                <Field label="目标 BPM" value={String(form.bpm_target)} onChangeText={(t) => set('bpm_target', Number(t))} keyboardType="number-pad" style={{ flex: 1 }} />
              </View>
              <Field label="建议时长（秒）" value={String(form.min_duration_sec)} onChangeText={(t) => set('min_duration_sec', Number(t))} keyboardType="number-pad" />
              {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
            </View>
          </ScrollView>
          <View style={styles.footer}>
            <Button title="取消" variant="outline" onPress={onCancel} style={{ flex: 1 }} disabled={saving} />
            <Button title="保存" onPress={save} loading={saving} style={{ flex: 1 }} />
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

function defaultValues(): TaskFormValues {
  return {
    title: '',
    description: '',
    instrument: '小鼓',
    difficulty: '初级',
    exercise_type: '',
    bpm_start: 60,
    bpm_target: 80,
    min_duration_sec: 300,
    task_type: 'free',
    assigned_member_ids: [],
  };
}

const styles = StyleSheet.create({
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)', justifyContent: 'flex-end' },
  sheet: {
    backgroundColor: colors.card,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    padding: spacing.lg,
    gap: spacing.md,
    maxHeight: '94%',
  },
  form: { gap: spacing.md },
  block: { gap: spacing.xs },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.xs },
  chip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 7,
    borderRadius: radius.sm,
    backgroundColor: colors.bg,
  },
  chipActive: { backgroundColor: colors.primary },
  chipText: { fontSize: font.small, color: colors.textSecondary },
  chipTextActive: { color: colors.white, fontWeight: '700' },
  memberRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.sm,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: colors.border,
  },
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
  memberName: { fontSize: font.body, color: colors.text, fontWeight: '600', flex: 1 },
  row: { flexDirection: 'row', gap: spacing.md },
  footer: { flexDirection: 'row', gap: spacing.md, paddingTop: spacing.xs },
});
