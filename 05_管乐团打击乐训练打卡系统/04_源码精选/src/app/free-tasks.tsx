import { ScrollView, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { useFreeTasks } from '@/hooks/useTasks';
import { colors, spacing } from '@/theme';
import { AppText, EmptyState, LoadingView } from '@/components/ui';
import { TaskCard } from '@/components/TaskCard';

export default function FreeTasksScreen() {
  const { tasks, loading, reload } = useFreeTasks();

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <AppText type="small" color={colors.textSecondary}>
          自由任务库 · 全员可见，任意选择练习
        </AppText>
        {loading ? (
          <LoadingView />
        ) : tasks.length === 0 ? (
          <EmptyState icon="🎯" title="暂无自由任务" hint="等待管理员发布自由任务" />
        ) : (
          tasks.map((t) => (
            <TaskCard
              key={t.id}
              task={t}
              onPress={() => router.push(`/practice/${t.id}`)}
            />
          ))
        )}
        <AppText type="tiny" color={colors.textSecondary} style={{ textAlign: 'center' }}>
          共 {loading ? '…' : tasks.length} 个自由任务
        </AppText>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { padding: spacing.lg, gap: spacing.md, paddingBottom: spacing.xxl },
});
