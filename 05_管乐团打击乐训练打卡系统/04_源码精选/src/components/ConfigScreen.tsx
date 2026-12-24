import { StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { colors, font, radius, spacing } from '@/theme';
import { Button, Card } from '@/components/ui';

export default function ConfigScreen() {
  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.content}>
        <Text style={styles.title}>🎵 打卡</Text>
        <Card style={{ gap: spacing.md }}>
          <Text style={styles.heading}>尚未配置 Supabase 后端</Text>
          <Text style={styles.body}>
            1. 在 supabase.com 创建项目{'\n'}
            2. 在 SQL Editor 执行 supabase/schema.sql{'\n'}
            3. 在 supabase/README.md 中按说明插入管理员邮箱{'\n'}
            4. 复制项目 URL 与 anon key 填入项目根目录 .env 文件{'\n'}
          </Text>
        </Card>
        <Text style={styles.hint}>配置完成后重新启动应用即可。</Text>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { flex: 1, padding: spacing.xl, justifyContent: 'center', gap: spacing.lg },
  title: { fontSize: 40, fontWeight: '800', textAlign: 'center', color: colors.primary },
  heading: { fontSize: font.subtitle, fontWeight: '700' },
  body: { fontSize: font.small, color: colors.textSecondary, lineHeight: 24 },
  hint: { fontSize: font.tiny, color: colors.textSecondary, textAlign: 'center' },
});
