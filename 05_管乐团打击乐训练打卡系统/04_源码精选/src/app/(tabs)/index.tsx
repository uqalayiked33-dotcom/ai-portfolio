import { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { useAuth } from '@/hooks/useAuth';
import { useMyDirectedTasks } from '@/hooks/useTasks';
import { fetchRecordsWithExtras } from '@/hooks/useRecords';
import { colors, font, radius, spacing } from '@/theme';
import { calculateStreak, formatDurationCn, localDateStrFromIso, nowDateStr } from '@/lib/utils';
import type { RecordWithExtras } from '@/types/db';
import { AppText, Button, Card, LoadingView, Tag } from '@/components/ui';
import { TaskCard } from '@/components/TaskCard';

function greeting(): string {
  const h = new Date().getHours();
  if (h < 6) return '夜深了';
  if (h < 12) return '早上好';
  if (h < 18) return '下午好';
  return '晚上好';
}

export default function HomeScreen() {
  const { profile } = useAuth();
  const { tasks: directed, loading: directedLoading, reload: reloadDirected } = useMyDirectedTasks(profile?.id ?? null);
  const [todayRecords, setTodayRecords] = useState<RecordWithExtras[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (profile?.role === 'admin') {
      router.replace('/records');
    }
  }, [profile?.role]);

  const load = useCallback(async () => {
    if (!profile) return;
    const today = nowDateStr();
    const records = await fetchRecordsWithExtras(
      profile.id,
      `${today}T00:00:00.000Z`,
      `${today}T23:59:59.999Z`,
    );
    setTodayRecords(records);
    setLoading(false);
  }, [profile]);

  useEffect(() => {
    load();
  }, [load]);

  if (!profile) return <LoadingView />;

  const streakDates = [nowDateStr(), ...todayRecords.map((r) => localDateStrFromIso(r.created_at))];
  const streak = calculateStreak(streakDates);
  const undone = directed.filter((t) => !t.completed).length;

  return (
    <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.header}>
        <View>
          <AppText type="small" color={colors.textSecondary}>
            {greeting()}，{profile.full_name || profile.phone || profile.email}
          </AppText>
          <AppText type="title" bold>今天也要认真练鼓 🥁</AppText>
        </View>
      </View>

      <View style={styles.statsRow}>
        <Card style={styles.statCard}>
          <Text style={styles.statValue}>🔥 {streak}</Text>
          <AppText type="tiny" color={colors.textSecondary}>连续训练（天）</AppText>
        </Card>
        <Card style={styles.statCard}>
          <Text style={styles.statValue}>📅 {todayRecords.length}</Text>
          <AppText type="tiny" color={colors.textSecondary}>今日打卡次数</AppText>
        </Card>
      </View>

      <Button title="去任务 →" onPress={() => router.push('/tasks')} />

      <View style={styles.section}>
        <View style={styles.sectionHead}>
          <AppText type="subtitle" bold>今日打卡</AppText>
          <Tag
            label={todayRecords.length > 0 ? `${todayRecords.length} 次` : '未打卡'}
            color={todayRecords.length > 0 ? '#D1FAE5' : '#FEF3C7'}
            textColor={todayRecords.length > 0 ? colors.success : colors.accent}
          />
        </View>
        {loading ? (
          <LoadingView />
        ) : todayRecords.length === 0 ? (
          <Card>
            <AppText type="small" color={colors.textSecondary}>
              今天还没打卡，去任务页开始练习吧
            </AppText>
          </Card>
        ) : (
          todayRecords.map((r) => (
            <Card key={r.id} style={styles.recRow}>
              <View style={{ flex: 1 }}>
                <AppText type="body" bold numberOfLines={1}>{r.task_title ?? '练习'}</AppText>
                <AppText type="tiny" color={colors.textSecondary}>
                  {formatDurationCn(r.duration_sec)}
                  {r.evaluation ? ` · ${r.evaluation.rating} 星` : ''}
                </AppText>
              </View>
              <Text style={styles.done}>✓</Text>
            </Card>
          ))
        )}
      </View>

      <View style={styles.section}>
        <View style={styles.sectionHead}>
          <AppText type="subtitle" bold>我的必练任务</AppText>
          {directedLoading ? null : (
            <Tag
              label={undone > 0 ? `${undone} 项待完成` : '全部完成'}
              color={undone > 0 ? '#FEF3C7' : '#D1FAE5'}
              textColor={undone > 0 ? colors.accent : colors.success}
            />
          )}
        </View>
        {directedLoading ? (
          <LoadingView />
        ) : directed.length === 0 ? (
          <Card>
            <AppText type="small" color={colors.textSecondary}>
              暂无必练任务，可先去「自由练习」练一段
            </AppText>
          </Card>
        ) : (
          directed.slice(0, 3).map((t) => (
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
        {directed.length > 3 ? (
          <Button title={`查看全部必练任务（${directed.length}）`} variant="ghost" onPress={() => router.push('/tasks')} />
        ) : null}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
  header: { marginTop: spacing.sm },
  statsRow: { flexDirection: 'row', gap: spacing.md },
  statCard: { flex: 1, alignItems: 'center' },
  statValue: { fontSize: 28, fontWeight: '800', color: colors.text },
  section: { gap: spacing.md },
  sectionHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  recRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  done: { color: colors.success, fontSize: 20, fontWeight: '800' },
});
