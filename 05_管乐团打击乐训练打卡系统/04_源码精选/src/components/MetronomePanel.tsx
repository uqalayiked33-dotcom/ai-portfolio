import { useEffect } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { colors, font, radius, spacing } from '@/theme';
import { useMetronome } from '@/hooks/useMetronome';
import { Tag } from '@/components/ui';

const BEAT_OPTIONS = [1, 2, 3, 4, 6];

export function MetronomePanel({
  initialBpm,
  targetBpm,
  onRunningChange,
  shouldStop,
}: {
  initialBpm?: number;
  targetBpm?: number;
  onRunningChange?: (running: boolean) => void;
  /** 外部传入 true 时强制停止节拍器（用于录音时释放音频通道） */
  shouldStop?: boolean;
}) {
  const { bpm, setBpm, beatsPerBar, setBeatsPerBar, running, setRunning, stop } =
    useMetronome(initialBpm ?? 60);

  // 外部要求停止时（如开始录音），立即停止节拍器
  useEffect(() => {
    if (shouldStop && running) {
      stop();
    }
  }, [shouldStop, running, stop]);

  const toggle = () => {
    const next = !running;
    setRunning(next);
    onRunningChange?.(next);
  };

  const adjust = (delta: number) => {
    setBpm(Math.max(20, Math.min(280, bpm + delta)));
  };

  return (
    <View style={styles.wrap}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>节拍器</Text>
        <Tag
          label={running ? '🔊 进行中' : '待机'}
          color={running ? '#D1FAE5' : colors.primaryLight}
          textColor={running ? colors.success : colors.primary}
        />
      </View>

      <View style={styles.bpmRow}>
        <Pressable style={styles.bpmBtn} onPress={() => adjust(-1)}>
          <Text style={styles.bpmBtnText}>−</Text>
        </Pressable>
        <View style={styles.bpmCenter}>
          <Text style={styles.bpmValue}>{bpm}</Text>
          <Text style={styles.bpmUnit}>BPM</Text>
        </View>
        <Pressable style={styles.bpmBtn} onPress={() => adjust(1)}>
          <Text style={styles.bpmBtnText}>+</Text>
        </Pressable>
      </View>

      {targetBpm && targetBpm > 0 ? (
        <Text style={styles.target}>目标速度 {targetBpm} BPM</Text>
      ) : null}

      <View style={styles.beatRow}>
        <Text style={styles.beatLabel}>拍号</Text>
        {BEAT_OPTIONS.map((n) => {
          const active = beatsPerBar === n;
          return (
            <Pressable
              key={n}
              onPress={() => setBeatsPerBar(n)}
              style={[styles.beatChip, active && styles.beatChipActive]}
            >
              <Text style={[styles.beatChipText, active && styles.beatChipTextActive]}>
                {n}/4
              </Text>
            </Pressable>
          );
        })}
      </View>

      <Pressable
        onPress={toggle}
        style={[styles.startBtn, running && styles.startBtnStop]}
      >
        <Text style={styles.startBtnText}>{running ? '停止节拍' : '开始节拍'}</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { gap: spacing.md, paddingVertical: spacing.xs },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  headerTitle: { fontSize: font.subtitle, fontWeight: '700' },
  bpmRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: spacing.xl },
  bpmBtn: {
    width: 52,
    height: 52,
    borderRadius: radius.full,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  bpmBtnText: { fontSize: 30, fontWeight: '700', color: colors.primary },
  bpmCenter: { alignItems: 'center', minWidth: 110 },
  bpmValue: { fontSize: 52, fontWeight: '800', color: colors.text, fontVariant: ['tabular-nums'] },
  bpmUnit: { fontSize: font.small, color: colors.textSecondary, marginTop: -4 },
  target: { textAlign: 'center', color: colors.accent, fontWeight: '700', fontSize: font.small },
  beatRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: spacing.sm },
  beatLabel: { fontSize: font.small, color: colors.textSecondary, marginRight: spacing.xs },
  beatChip: {
    paddingHorizontal: spacing.md,
    paddingVertical: 6,
    borderRadius: radius.sm,
    backgroundColor: colors.bg,
  },
  beatChipActive: { backgroundColor: colors.primary },
  beatChipText: { fontSize: font.small, color: colors.textSecondary, fontWeight: '600' },
  beatChipTextActive: { color: colors.white },
  startBtn: {
    backgroundColor: colors.primary,
    borderRadius: radius.md,
    paddingVertical: 14,
    alignItems: 'center',
  },
  startBtnStop: { backgroundColor: colors.danger },
  startBtnText: { color: colors.white, fontWeight: '700', fontSize: font.body },
});
