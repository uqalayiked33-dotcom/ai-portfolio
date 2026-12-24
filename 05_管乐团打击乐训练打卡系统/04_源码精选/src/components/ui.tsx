import React from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleProp,
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  TextStyle,
  View,
  ViewProps,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { colors, font, radius, spacing } from '@/theme';

export function Screen({
  children,
  style,
  scroll,
  contentStyle,
}: {
  children: React.ReactNode;
  style?: ViewProps['style'];
  scroll?: boolean;
  contentStyle?: ViewProps['style'];
}) {
  return (
    <SafeAreaView edges={['top', 'left', 'right']} style={[styles.screen, style]}>
      <View style={[styles.content, contentStyle]}>{children}</View>
    </SafeAreaView>
  );
}

export function Card({ children, style }: { children: React.ReactNode; style?: ViewProps['style'] }) {
  return <View style={[styles.card, style]}>{children}</View>;
}

export function AppText({
  children,
  type = 'body',
  color,
  bold,
  style,
  numberOfLines,
}: {
  children: React.ReactNode;
  type?: 'title' | 'subtitle' | 'body' | 'small' | 'tiny';
  color?: string;
  bold?: boolean;
  style?: StyleProp<TextStyle>;
  numberOfLines?: number;
}) {
  return (
    <Text
      numberOfLines={numberOfLines}
      style={[
        styles.text,
        styles[type],
        bold && styles.bold,
        color ? { color } : null,
        style,
      ]}
    >
      {children}
    </Text>
  );
}

export function Button({
  title,
  onPress,
  variant = 'primary',
  loading = false,
  disabled = false,
  style,
  compact,
}: {
  title: string;
  onPress: () => void;
  variant?: 'primary' | 'outline' | 'danger' | 'ghost' | 'success';
  loading?: boolean;
  disabled?: boolean;
  style?: ViewProps['style'];
  compact?: boolean;
}) {
  const bg = {
    primary: colors.primary,
    outline: 'transparent',
    danger: colors.danger,
    ghost: 'transparent',
    success: colors.success,
  }[variant];
  const border =
    variant === 'outline' || variant === 'ghost' ? colors.border : 'transparent';
  const fg = variant === 'outline' || variant === 'ghost' ? colors.primary : colors.white;
  return (
    <Pressable
      disabled={disabled || loading}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        compact && styles.buttonCompact,
        { backgroundColor: bg, borderColor: border, borderWidth: variant === 'outline' || variant === 'ghost' ? 1 : 0 },
        (disabled || loading) && styles.buttonDisabled,
        pressed && !disabled && styles.buttonPressed,
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={fg} />
      ) : (
        <Text style={[styles.buttonText, { color: fg }, compact && styles.buttonTextCompact]}>{title}</Text>
      )}
    </Pressable>
  );
}

export function Tag({
  label,
  color = colors.primaryLight,
  textColor = colors.primary,
  style,
}: {
  label: string;
  color?: string;
  textColor?: string;
  style?: ViewProps['style'];
}) {
  if (!label) return null;
  return (
    <View style={[styles.tag, { backgroundColor: color }, style]}>
      <Text style={[styles.tagText, { color: textColor }]}>{label}</Text>
    </View>
  );
}

export function Field({
  label,
  ...props
}: { label: string } & TextInputProps) {
  return (
    <View style={styles.field}>
      <AppText type="small" color={colors.textSecondary}>
        {label}
      </AppText>
      <TextInput
        placeholderTextColor={colors.border}
        style={styles.input}
        {...props}
      />
    </View>
  );
}

export function EmptyState({
  icon = '📭',
  title,
  hint,
}: {
  icon?: string;
  title: string;
  hint?: string;
}) {
  return (
    <View style={styles.empty}>
      <AppText type="title">{icon}</AppText>
      <AppText type="subtitle" bold>
        {title}
      </AppText>
      {hint ? (
        <AppText type="small" color={colors.textSecondary} style={styles.emptyHint}>
          {hint}
        </AppText>
      ) : null}
    </View>
  );
}

export function LoadingView({ label = '加载中…' }: { label?: string }) {
  return (
    <View style={styles.loading}>
      <ActivityIndicator color={colors.primary} size="large" />
      <AppText type="small" color={colors.textSecondary}>
        {label}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { flex: 1, padding: spacing.lg, gap: spacing.md },
  card: {
    backgroundColor: colors.card,
    borderRadius: radius.md,
    padding: spacing.lg,
    gap: spacing.sm,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border,
    shadowColor: colors.shadow,
    shadowOpacity: 0.04,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 2 },
    elevation: 1,
  },
  text: { color: colors.text },
  title: { fontSize: font.title, lineHeight: 30 },
  subtitle: { fontSize: font.subtitle, lineHeight: 24 },
  body: { fontSize: font.body, lineHeight: 21 },
  small: { fontSize: font.small, lineHeight: 18 },
  tiny: { fontSize: font.tiny, lineHeight: 15 },
  bold: { fontWeight: '700' },
  button: {
    borderRadius: radius.md,
    paddingVertical: 14,
    paddingHorizontal: spacing.lg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonCompact: { paddingVertical: 9, paddingHorizontal: spacing.md },
  buttonDisabled: { opacity: 0.5 },
  buttonPressed: { opacity: 0.85 },
  buttonText: { fontSize: font.body, fontWeight: '700' },
  buttonTextCompact: { fontSize: font.small },
  tag: {
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.sm,
    paddingVertical: 3,
    borderRadius: radius.sm,
  },
  tagText: { fontSize: font.tiny, fontWeight: '700' },
  field: { gap: spacing.xs },
  input: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.sm,
    paddingHorizontal: spacing.md,
    paddingVertical: 11,
    fontSize: font.body,
    color: colors.text,
    backgroundColor: colors.white,
  },
  empty: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: spacing.xxl,
    gap: spacing.sm,
  },
  emptyHint: { textAlign: 'center', paddingHorizontal: spacing.xl },
  loading: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: spacing.xxl,
    gap: spacing.sm,
  },
});
