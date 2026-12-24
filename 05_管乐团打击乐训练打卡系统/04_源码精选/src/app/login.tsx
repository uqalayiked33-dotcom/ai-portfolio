import { useState } from 'react';
import { KeyboardAvoidingView, Platform, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuth } from '@/hooks/useAuth';
import { colors, font, spacing } from '@/theme';
import { AppText, Button, Field } from '@/components/ui';
import { phoneDigits } from '@/lib/utils';

export default function LoginScreen() {
  const { signIn } = useAuth();
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    if (phoneDigits(phone).length !== 11) {
      setError('请输入正确的 11 位手机号');
      return;
    }
    if (!password) {
      setError('请输入密码');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await signIn(phone, password);
    } catch (e) {
      setError('登录失败：手机号或密码不正确');
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.screen}>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <View style={styles.content}>
          <Text style={styles.logo}>🥁</Text>
          <Text style={styles.title}>打击乐训练打卡</Text>
          <AppText color={colors.textSecondary} style={{ textAlign: 'center' }}>
            登录以开始今日练习
          </AppText>

          <View style={styles.form}>
            <Field
              label="手机号"
              value={phone}
              onChangeText={setPhone}
              placeholder="请输入手机号"
              keyboardType="phone-pad"
              maxLength={11}
            />
            <Field
              label="密码"
              value={password}
              onChangeText={setPassword}
              placeholder="••••••••"
              secureTextEntry
            />
            {error ? <AppText type="small" color={colors.danger}>{error}</AppText> : null}
            <Button title="登录" onPress={submit} loading={loading} />
          </View>

          <View style={styles.footer}>
            <AppText type="small" color={colors.textSecondary} style={{ textAlign: 'center' }}>
              账号由管理员统一创建，密码遗忘请联系管理员重置
            </AppText>
          </View>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  flex: { flex: 1 },
  content: { flex: 1, padding: spacing.xl, justifyContent: 'center', gap: spacing.md },
  logo: { fontSize: 56, textAlign: 'center' },
  title: { fontSize: 26, fontWeight: '800', textAlign: 'center', color: colors.text },
  form: { gap: spacing.md, marginTop: spacing.lg },
  footer: { marginTop: spacing.lg, paddingHorizontal: spacing.md },
});
