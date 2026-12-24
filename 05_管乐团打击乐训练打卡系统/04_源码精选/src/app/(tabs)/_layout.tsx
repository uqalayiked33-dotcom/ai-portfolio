import { Tabs } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import type { ColorValue } from 'react-native';
import { useAuth } from '@/hooks/useAuth';
import { colors } from '@/theme';
import { LoadingView } from '@/components/ui';

type IconName = keyof typeof Ionicons.glyphMap;

function TabIcon({ name, focused, color }: { name: IconName; focused: boolean; color: ColorValue }) {
  return <Ionicons name={focused ? name : (`${name}-outline` as IconName)} size={22} color={color} />;
}

export default function TabsLayout() {
  const { profile, initialized } = useAuth();

  if (!initialized) return <LoadingView />;
  const isAdmin = profile?.role === 'admin';

  const base = {
    tabBarActiveTintColor: colors.primary,
    tabBarInactiveTintColor: colors.textSecondary,
    headerShown: false,
    tabBarStyle: { backgroundColor: colors.card, borderTopColor: colors.border },
  } as const;

  return (
    <Tabs screenOptions={base}>
      <Tabs.Screen
        name="index"
        options={{
          title: '首页',
          href: isAdmin ? null : '/',
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="home" focused={focused} color={color} />
          ),
        }}
      />
      <Tabs.Screen
        name="tasks"
        options={{
          title: isAdmin ? '任务库' : '任务',
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="musical-notes" focused={focused} color={color} />
          ),
        }}
      />
      <Tabs.Screen
        name="records"
        options={{
          title: '训练记录',
          href: isAdmin ? '/records' : null,
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="list" focused={focused} color={color} />
          ),
        }}
      />
      <Tabs.Screen
        name="members"
        options={{
          title: '成员',
          href: isAdmin ? '/members' : null,
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="people" focused={focused} color={color} />
          ),
        }}
      />
      <Tabs.Screen
        name="calendar"
        options={{
          title: '打卡',
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="calendar" focused={focused} color={color} />
          ),
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: '我的',
          tabBarIcon: ({ color, focused }) => (
            <TabIcon name="person" focused={focused} color={color} />
          ),
        }}
      />
    </Tabs>
  );
}
