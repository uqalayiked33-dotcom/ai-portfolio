import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import type { Profile } from '@/types/db';
import { colors, font, radius, spacing } from '@/theme';

export function MemberPicker({
  members,
  selectedId,
  onSelect,
}: {
  members: Profile[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  if (members.length === 0) {
    return <Text style={styles.none}>暂无成员</Text>;
  }
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false}>
      <View style={styles.row}>
        {members.map((m) => {
          const active = m.id === selectedId;
          return (
            <Pressable
              key={m.id}
              onPress={() => onSelect(m.id)}
              style={[styles.chip, active && styles.chipActive]}
            >
              <View style={[styles.avatar, active && styles.avatarActive]}>
                <Text style={[styles.avatarText, active && styles.avatarTextActive]}>
                  {(m.full_name || m.email || '?').slice(0, 1).toUpperCase()}
                </Text>
              </View>
              <View style={{ alignItems: 'center' }}>
                <Text style={[styles.name, active && styles.nameActive]} numberOfLines={1}>
                  {m.full_name || m.email}
                </Text>
                {m.department ? (
                  <Text style={styles.dept} numberOfLines={1}>{m.department}</Text>
                ) : null}
              </View>
            </Pressable>
          );
        })}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  none: { color: colors.textSecondary, fontSize: font.small, paddingVertical: spacing.md },
  row: { flexDirection: 'row', gap: spacing.sm, paddingVertical: spacing.xs },
  chip: {
    alignItems: 'center',
    gap: spacing.xs,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.md,
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.border,
    minWidth: 88,
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  avatar: {
    width: 34,
    height: 34,
    borderRadius: radius.full,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarActive: { backgroundColor: colors.white },
  avatarText: { color: colors.primary, fontWeight: '800', fontSize: font.small },
  avatarTextActive: { color: colors.primary },
  name: { fontSize: font.tiny, color: colors.text, fontWeight: '600', maxWidth: 76 },
  nameActive: { color: colors.white },
  dept: { fontSize: 10, color: colors.textSecondary, maxWidth: 76 },
});
