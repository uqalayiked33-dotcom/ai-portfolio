import { useEffect, useState } from 'react';
import { Alert, Modal, ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { useAuth } from '@/hooks/useAuth';
import { useMembers } from '@/hooks/useRecords';
import { useDirectedTasks, fetchAssignmentsForMember, setMemberTaskAssignments } from '@/hooks/useTasks';
import { createMember, deleteMember, resetMemberPassword } from '@/lib/edge';
import { colors, radius, spacing } from '@/theme';
import { formatPhone, phoneDigits } from '@/lib/utils';
import type { Profile } from '@/types/db';
import { AppText, Button, Card, EmptyState, Field, LoadingView, Tag } from '@/components/ui';
import { AssignmentModal } from '@/components/AssignmentModal';

export default function MembersScreen() {
  const { profile } = useAuth();
  const { members, loading, reload } = useMembers();

  const [addVisible, setAddVisible] = useState(false);
  const [resetTarget, setResetTarget] = useState<Profile | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [assignTarget, setAssignTarget] = useState<Profile | null>(null);
  const [assignCurrent, setAssignCurrent] = useState<string[]>([]);
  const [assignSaving, setAssignSaving] = useState(false);
  const { tasks: directedTasks, loading: directedLoading } = useDirectedTasks();

  const [form, setForm] = useState({ phone: '', full_name: '', department: '', instrument: '', password: '' });
  const [newPassword, setNewPassword] = useState('');

  useEffect(() => {
    if (profile?.role !== 'admin') {
      router.replace('/records');
    }
  }, [profile?.role]);

  if (profile?.role !== 'admin') return null;

  const openAdd = () => {
    setForm({ phone: '', full_name: '', department: '', instrument: '', password: '' });
    setError(null);
    setAddVisible(true);
  };

  const submitAdd = async () => {
    setError(null);
    if (phoneDigits(form.phone).length !== 11) {
      setError('请输入正确的 11 位手机号');
      return;
    }
    if (form.password.length < 6) {
      setError('初始密码至少 6 位');
      return;
    }
    setSaving(true);
    try {
      await createMember({
        phone: form.phone,
        full_name: form.full_name,
        department: form.department,
        instrument: form.instrument,
        password: form.password,
      });
      setAddVisible(false);
      await reload();
      Alert.alert('添加成功', '成员已可凭手机号+密码登录');
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const submitReset = async () => {
    if (!resetTarget) return;
    setError(null);
    if (newPassword.length < 6) {
      setError('新密码至少 6 位');
      return;
    }
    setSaving(true);
    try {
      await resetMemberPassword(resetTarget.id, newPassword);
      setResetTarget(null);
      Alert.alert('重置成功', `${resetTarget.full_name || resetTarget.phone} 的新密码已生效`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = (m: Profile) => {
    Alert.alert(
      '删除成员',
      `确定删除「${m.full_name || m.phone || m.email}」吗？\n将删除其账号、全部训练记录、评价与音频，且不可恢复。`,
      [
        { text: '取消', style: 'cancel' },
        {
          text: '删除',
          style: 'destructive',
          onPress: async () => {
            try {
              await deleteMember(m.id);
              await reload();
              Alert.alert('已删除', '成员账号与相关数据已删除');
            } catch (e) {
              Alert.alert('删除失败', e instanceof Error ? e.message : String(e));
            }
          },
        },
      ],
    );
  };

  const openAssign = async (m: Profile) => {
    const ids = await fetchAssignmentsForMember(m.id);
    setAssignCurrent(ids);
    setAssignTarget(m);
  };

  const saveAssign = async (selected: string[]) => {
    if (!assignTarget || !profile) return;
    setAssignSaving(true);
    try {
      await setMemberTaskAssignments(assignTarget.id, selected, profile.id);
      setAssignTarget(null);
    } catch (e) {
      Alert.alert('分配失败', e instanceof Error ? e.message : String(e));
    } finally {
      setAssignSaving(false);
    }
  };

  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <AppText type="title" bold>成员管理</AppText>
        <Button title="＋ 添加" compact onPress={openAdd} />
      </View>

      {loading ? (
        <LoadingView />
      ) : members.length === 0 ? (
        <EmptyState icon="👥" title="还没有成员" hint="点击「添加」录入成员手机号与初始密码" />
      ) : (
        <ScrollView contentContainerStyle={styles.list} showsVerticalScrollIndicator={false}>
          {members.map((m) => (
            <Card key={m.id} style={styles.row}>
              <View style={{ flex: 1, gap: 2 }}>
                <View style={styles.nameRow}>
                  <AppText type="body" bold numberOfLines={1}>{m.full_name || '未命名'}</AppText>
                  <Tag label="成员" color={colors.primaryLight} textColor={colors.primary} />
                </View>
                <AppText type="tiny" color={colors.textSecondary}>
                  {formatPhone(m.phone)} · {m.department || '—'} · {m.instrument || '—'}
                </AppText>
              </View>
              <View style={styles.btnCol}>
                <Button title="分配任务" compact onPress={() => openAssign(m)} />
                <Button
                  title="重置密码"
                  variant="outline"
                  compact
                  onPress={() => {
                    setNewPassword('');
                    setError(null);
                    setResetTarget(m);
                  }}
                />
                <Button title="删除" variant="danger" compact onPress={() => confirmDelete(m)} />
              </View>
            </Card>
          ))}
        </ScrollView>
      )}

      {/* 添加成员 */}
      <Modal visible={addVisible} transparent animationType="fade" onRequestClose={() => setAddVisible(false)}>
        <View style={styles.overlay}>
          <View style={styles.sheet}>
            <AppText type="subtitle" bold>添加成员</AppText>
            <Field label="手机号 *" value={form.phone} onChangeText={(t) => setForm((f) => ({ ...f, phone: t }))} keyboardType="phone-pad" maxLength={11} placeholder="11 位手机号" />
            <Field label="姓名" value={form.full_name} onChangeText={(t) => setForm((f) => ({ ...f, full_name: t }))} />
            <Field label="部门 / 声部" value={form.department} onChangeText={(t) => setForm((f) => ({ ...f, department: t }))} placeholder="如：打击乐一组" />
            <Field label="乐器" value={form.instrument} onChangeText={(t) => setForm((f) => ({ ...f, instrument: t }))} placeholder="如：小鼓" />
            <Field label="初始密码 *（至少6位）" value={form.password} onChangeText={(t) => setForm((f) => ({ ...f, password: t }))} secureTextEntry />
            {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
            <View style={styles.btnRow}>
              <Button title="取消" variant="outline" onPress={() => setAddVisible(false)} style={{ flex: 1 }} disabled={saving} />
              <Button title="创建账号" onPress={submitAdd} loading={saving} style={{ flex: 1 }} />
            </View>
          </View>
        </View>
      </Modal>

      {/* 重置密码 */}
      <Modal visible={!!resetTarget} transparent animationType="fade" onRequestClose={() => setResetTarget(null)}>
        <View style={styles.overlay}>
          <View style={styles.sheet}>
            <AppText type="subtitle" bold>重置密码</AppText>
            <AppText type="small" color={colors.textSecondary}>
              {resetTarget?.full_name || resetTarget?.phone}（{formatPhone(resetTarget?.phone)}）
            </AppText>
            <Field label="新密码 *（至少6位）" value={newPassword} onChangeText={setNewPassword} secureTextEntry />
            {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
            <View style={styles.btnRow}>
              <Button title="取消" variant="outline" onPress={() => setResetTarget(null)} style={{ flex: 1 }} disabled={saving} />
              <Button title="确认重置" onPress={submitReset} loading={saving} style={{ flex: 1 }} />
            </View>
          </View>
        </View>
      </Modal>
      {/* 分配任务 */}
      <AssignmentModal
        visible={!!assignTarget}
        title={assignTarget ? `给「${assignTarget.full_name || assignTarget.phone}」分配任务` : ''}
        options={directedTasks.map((t) => ({
          id: t.id,
          label: t.title,
          sub: `${t.instrument || '练习'} · BPM ${t.bpm_start}→${t.bpm_target}`,
        }))}
        current={assignCurrent}
        saving={assignSaving}
        onCancel={() => setAssignTarget(null)}
        onSave={saveAssign}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: spacing.lg, gap: spacing.md },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  list: { gap: spacing.md, paddingBottom: spacing.xxl },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  btnCol: { gap: spacing.sm },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)', justifyContent: 'center', padding: spacing.xl },
  sheet: { backgroundColor: colors.card, borderRadius: radius.lg, padding: spacing.xl, gap: spacing.md },
  btnRow: { flexDirection: 'row', gap: spacing.md, marginTop: spacing.xs },
});
