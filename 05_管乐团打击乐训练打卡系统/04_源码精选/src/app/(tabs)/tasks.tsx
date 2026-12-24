import { useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { useAuth } from '@/hooks/useAuth';
import {
  clearTaskAssignments,
  fetchAssignmentsForTask,
  setTaskAssignments,
  useFreeTasks,
  useMyDirectedTasks,
  useTasks,
} from '@/hooks/useTasks';
import { useMembers } from '@/hooks/useRecords';
import { colors, font, radius, spacing } from '@/theme';
import type { TaskFormValues, TrainingTask } from '@/types/db';
import { AppText, Button, EmptyState, LoadingView, Tag } from '@/components/ui';
import { TaskCard } from '@/components/TaskCard';
import { TaskFormModal } from '@/components/TaskFormModal';
import { AssignmentModal } from '@/components/AssignmentModal';

export default function TasksScreen() {
  const { profile } = useAuth();
  if (profile?.role === 'admin') return <AdminTasksScreen />;
  return <MemberTasksScreen />;
}

/* ---------------- 成员端：我的必练任务 + 自由练习入口 ---------------- */

function MemberTasksScreen() {
  const { profile } = useAuth();
  const { tasks, loading, reload } = useMyDirectedTasks(profile?.id ?? null);
  const { tasks: freeTasks, loading: freeLoading } = useFreeTasks();

  return (
    <ScrollView contentContainerStyle={styles.memberContent} showsVerticalScrollIndicator={false}>
      <AppText type="title" bold>我的任务</AppText>

      <Pressable style={styles.freeEntry} onPress={() => router.push('/free-tasks')}>
        <View style={{ flex: 1 }}>
          <AppText type="subtitle" bold>🎯 自由练习</AppText>
          <AppText type="tiny" color={colors.textSecondary}>
            自由任务库共 {freeLoading ? '…' : freeTasks.length} 个任务，想练哪首练哪首
          </AppText>
        </View>
        <Text style={styles.chevron}>›</Text>
      </Pressable>

      <AppText type="subtitle" bold>必练任务</AppText>
      {loading ? (
        <LoadingView />
      ) : tasks.length === 0 ? (
        <EmptyState icon="📌" title="暂无必练任务" hint="等待管理员为你分配定向任务" />
      ) : (
        tasks.map((t) => (
          <TaskCard
            key={t.id}
            task={t}
            onPress={() => router.push(`/practice/${t.id}`)}
            right={
              <Tag
                label={t.completed ? '✅ 已完成' : '未完成'}
                color={t.completed ? '#D1FAE5' : '#FEF3C7'}
                textColor={t.completed ? colors.success : colors.accent}
              />
            }
          />
        ))
      )}
      <Button title="刷新" variant="ghost" onPress={reload} />
    </ScrollView>
  );
}

/* ---------------- 管理员端：任务库管理 ---------------- */

function AdminTasksScreen() {
  const { profile } = useAuth();
  const { tasks, loading, reload, createTask, updateTask, deleteTask } = useTasks();
  const { members } = useMembers();

  const [modalVisible, setModalVisible] = useState(false);
  const [editing, setEditing] = useState<TrainingTask | null>(null);
  const [editAssignments, setEditAssignments] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const [assignTask, setAssignTask] = useState<TrainingTask | null>(null);
  const [assignCurrent, setAssignCurrent] = useState<string[]>([]);
  const [assignSaving, setAssignSaving] = useState(false);

  const openCreate = () => {
    setEditing(null);
    setEditAssignments([]);
    setModalVisible(true);
  };

  const openEdit = async (task: TrainingTask) => {
    const ids = await fetchAssignmentsForTask(task.id);
    setEditAssignments(ids);
    setEditing(task);
    setModalVisible(true);
  };

  const openAssign = async (task: TrainingTask) => {
    const ids = await fetchAssignmentsForTask(task.id);
    setAssignCurrent(ids);
    setAssignTask(task);
  };

  const handleSave = async (values: TaskFormValues) => {
    setSaving(true);
    try {
      if (editing) {
        await updateTask(editing.id, values);
        if (values.task_type === 'free') await clearTaskAssignments(editing.id);
        else await setTaskAssignments(editing.id, values.assigned_member_ids, profile!.id);
      } else {
        const id = await createTask(values);
        if (values.task_type === 'directed') {
          await setTaskAssignments(id, values.assigned_member_ids, profile!.id);
        }
      }
      setModalVisible(false);
      reload();
    } catch (e) {
      Alert.alert('保存失败', e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveAssign = async (selected: string[]) => {
    if (!assignTask) return;
    setAssignSaving(true);
    try {
      await setTaskAssignments(assignTask.id, selected, profile!.id);
      setAssignTask(null);
    } catch (e) {
      Alert.alert('分配失败', e instanceof Error ? e.message : String(e));
    } finally {
      setAssignSaving(false);
    }
  };

  const confirmDelete = (task: TrainingTask) => {
    Alert.alert('删除任务', `确定删除「${task.title}」吗？已有打卡记录仍会保留。`, [
      { text: '取消', style: 'cancel' },
      {
        text: '删除',
        style: 'destructive',
        onPress: async () => {
          try {
            await deleteTask(task.id);
          } catch (e) {
            Alert.alert('删除失败', e instanceof Error ? e.message : String(e));
          }
        },
      },
    ]);
  };

  return (
    <View style={styles.screen}>
      <View style={styles.header}>
        <AppText type="title" bold>任务库管理</AppText>
        <Button title="＋ 新建" compact onPress={openCreate} />
      </View>

      {loading ? (
        <LoadingView />
      ) : tasks.length === 0 ? (
        <EmptyState icon="🎼" title="任务库是空的" hint="点击右上角「新建」创建第一个任务" />
      ) : (
        <ScrollView contentContainerStyle={styles.list} showsVerticalScrollIndicator={false}>
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onPress={() => openEdit(task)}
              right={
                <Pressable
                  hitSlop={10}
                  onPress={() => {
                    Alert.alert('任务「' + task.title + '」', undefined, [
                      { text: '取消', style: 'cancel' },
                      ...(task.task_type === 'directed'
                        ? [{ text: '分配成员', onPress: () => openAssign(task) }]
                        : []),
                      { text: '编辑', onPress: () => openEdit(task) },
                      { text: '删除', style: 'destructive' as const, onPress: () => confirmDelete(task) },
                    ]);
                  }}
                  style={styles.menuBtn}
                >
                  <Text style={styles.menuText}>⋯</Text>
                </Pressable>
              }
            />
          ))}
        </ScrollView>
      )}

      <TaskFormModal
        visible={modalVisible}
        initial={editing}
        members={members}
        assignments={editAssignments}
        saving={saving}
        onCancel={() => setModalVisible(false)}
        onSave={handleSave}
      />

      <AssignmentModal
        visible={!!assignTask}
        title={assignTask ? `分配「${assignTask.title}」给成员` : ''}
        options={members.map((m) => ({
          id: m.id,
          label: m.full_name || m.phone || m.email,
          sub: m.department ? `${m.department}${m.instrument ? ' · ' + m.instrument : ''}` : m.instrument,
        }))}
        current={assignCurrent}
        saving={assignSaving}
        onCancel={() => setAssignTask(null)}
        onSave={handleSaveAssign}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, padding: spacing.lg, gap: spacing.md },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  list: { gap: spacing.md, paddingBottom: spacing.xxl },
  menuBtn: { paddingHorizontal: spacing.sm },
  menuText: { fontSize: 22, color: colors.textSecondary, fontWeight: '800' },
  memberContent: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
  freeEntry: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#D1FAE5',
    borderRadius: radius.md,
    padding: spacing.lg,
    gap: spacing.sm,
  },
  chevron: { fontSize: 28, color: colors.success, fontWeight: '700' },
});
