import { useCallback, useEffect, useState } from 'react';
import { Modal, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useAuth } from '@/hooks/useAuth';
import { fetchRecordsWithExtras } from '@/hooks/useRecords';
import { colors, font, radius, spacing } from '@/theme';
import { calculateStreak, formatPhone, localDateStrFromIso } from '@/lib/utils';
import { AppText, Button, Card, Field, LoadingView, Tag } from '@/components/ui';

export default function ProfileScreen() {
  const { profile, signOut, updateProfile } = useAuth();
  const [streak, setStreak] = useState(0);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ full_name: '', department: '', instrument: '' });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!profile) return;
    setForm({
      full_name: profile.full_name,
      department: profile.department,
      instrument: profile.instrument,
    });
    fetchRecordsWithExtras(profile.id).then((rows) => {
      setStreak(calculateStreak(rows.map((r) => localDateStrFromIso(r.created_at))));
    });
  }, [profile]);

  if (!profile) return <LoadingView />;

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      await updateProfile({
        full_name: form.full_name,
        department: form.department,
        instrument: form.instrument,
      });
      setEditing(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <AppText type="title" bold>我的</AppText>

      <Card style={styles.profileCard}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{(profile.full_name || profile.email || '?').slice(0, 1).toUpperCase()}</Text>
        </View>
        <View style={{ flex: 1 }}>
          <AppText type="subtitle" bold>{profile.full_name || '未设置姓名'}</AppText>
          <AppText type="small" color={colors.textSecondary}>{formatPhone(profile.phone) || profile.email}</AppText>
        </View>
        <Tag
          label={profile.role === 'admin' ? '管理员' : '成员'}
          color={profile.role === 'admin' ? '#FEF3C7' : colors.primaryLight}
          textColor={profile.role === 'admin' ? colors.accent : colors.primary}
        />
      </Card>

      <View style={styles.statsRow}>
        <Card style={styles.statCard}>
          <Text style={styles.statValue}>🔥 {streak}</Text>
          <AppText type="tiny" color={colors.textSecondary}>连续训练（天）</AppText>
        </Card>
      </View>

      <Card>
        <View style={styles.infoRow}>
          <AppText type="small" color={colors.textSecondary} style={{ width: 70 }}>手机号</AppText>
          <AppText type="body">{formatPhone(profile.phone) || '—'}</AppText>
        </View>
        <View style={styles.infoRow}>
          <AppText type="small" color={colors.textSecondary} style={{ width: 70 }}>部门/声部</AppText>
          <AppText type="body">{profile.department || '—'}</AppText>
        </View>
        <View style={styles.infoRow}>
          <AppText type="small" color={colors.textSecondary} style={{ width: 70 }}>乐器</AppText>
          <AppText type="body">{profile.instrument || '—'}</AppText>
        </View>
      </Card>

      <Button title="编辑个人信息" variant="outline" onPress={() => setEditing(true)} />
      <Button title="退出登录" variant="danger" onPress={signOut} />

      <AppText type="tiny" color={colors.textSecondary} style={{ textAlign: 'center', marginTop: spacing.md }}>
        打卡训练系统 v1.0.0 · OTA 演示
      </AppText>

      <Modal visible={editing} transparent animationType="fade" onRequestClose={() => setEditing(false)}>
        <View style={styles.overlay}>
          <View style={styles.sheet}>
            <AppText type="subtitle" bold>编辑个人信息</AppText>
            <Field label="姓名" value={form.full_name} onChangeText={(t) => setForm((f) => ({ ...f, full_name: t }))} />
            <Field label="部门/声部" value={form.department} onChangeText={(t) => setForm((f) => ({ ...f, department: t }))} />
            <Field label="乐器" value={form.instrument} onChangeText={(t) => setForm((f) => ({ ...f, instrument: t }))} />
            {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
            <View style={styles.row}>
              <Button title="取消" variant="outline" onPress={() => setEditing(false)} style={{ flex: 1 }} disabled={saving} />
              <Button title="保存" onPress={save} loading={saving} style={{ flex: 1 }} />
            </View>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
  profileCard: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  avatar: {
    width: 52,
    height: 52,
    borderRadius: radius.full,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: { color: colors.primary, fontSize: 22, fontWeight: '800' },
  statsRow: { flexDirection: 'row', gap: spacing.md },
  statCard: { flex: 1, alignItems: 'center' },
  statValue: { fontSize: 28, fontWeight: '800', color: colors.accent },
  infoRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: spacing.xs },
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)', justifyContent: 'center', padding: spacing.xl },
  sheet: { backgroundColor: colors.card, borderRadius: radius.lg, padding: spacing.xl, gap: spacing.md },
  row: { flexDirection: 'row', gap: spacing.md, marginTop: spacing.xs },
});
