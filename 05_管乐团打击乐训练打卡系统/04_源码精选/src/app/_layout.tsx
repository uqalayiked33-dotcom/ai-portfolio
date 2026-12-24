import { useEffect, useState } from 'react';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { isSupabaseConfigured } from '@/lib/supabase';
import { useAuth } from '@/hooks/useAuth';
import { colors } from '@/theme';
import ConfigScreen from '@/components/ConfigScreen';

SplashScreen.preventAutoHideAsync().catch(() => {});

export default function RootLayout() {
  const { session, initialized } = useAuth();
  const [showConfig] = useState(!isSupabaseConfigured);

  useEffect(() => {
    if (initialized) SplashScreen.hideAsync().catch(() => {});
  }, [initialized]);

  if (showConfig) return <ConfigScreen />;
  if (!initialized) return null;

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <StatusBar style="dark" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
        <Stack.Protected guard={!!session}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen
            name="practice/[taskId]"
            options={{ headerShown: true, title: '练习', headerTintColor: colors.primary, headerStyle: { backgroundColor: colors.bg } }}
          />
          <Stack.Screen
            name="free-tasks"
            options={{ headerShown: true, title: '自由练习', headerTintColor: colors.primary, headerStyle: { backgroundColor: colors.bg } }}
          />
        </Stack.Protected>
        <Stack.Protected guard={!session}>
          <Stack.Screen name="login" />
        </Stack.Protected>
      </Stack>
    </GestureHandlerRootView>
  );
}
