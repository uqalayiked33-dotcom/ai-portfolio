import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import { colors, font, radius, spacing } from '@/theme';
import { formatDuration } from '@/lib/utils';

export function AudioPlayerInline({
  url,
  initialDurationSec,
}: {
  url: string;
  initialDurationSec?: number;
}) {
  const player = useAudioPlayer(url);
  const status = useAudioPlayerStatus(player);
  const [scrubbing] = useState(false);

  const current = Math.floor(status.currentTime ?? 0);
  const total = Math.floor(status.duration ?? initialDurationSec ?? 0);
  const progress = total > 0 ? Math.min(current / total, 1) : 0;

  const toggle = () => {
    if (status.playing) player.pause();
    else {
      if (current >= total && total > 0) player.seekTo(0);
      player.play();
    }
  };

  return (
    <View style={styles.wrap}>
      <Pressable onPress={toggle} style={[styles.playBtn, status.playing && styles.playBtnActive]}>
        <Text style={styles.playIcon}>{status.playing ? '⏸' : '▶'}</Text>
      </Pressable>
      <View style={styles.body}>
        <View style={styles.bar}>
          <View style={[styles.barFill, { width: `${Math.round(progress * 100)}%` }]} />
        </View>
        <View style={styles.times}>
          <Text style={styles.time}>{formatDuration(current)}</Text>
          <Text style={styles.time}>{total > 0 ? formatDuration(total) : '—'}</Text>
        </View>
      </View>
      {!scrubbing && null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.primaryLight,
    borderRadius: radius.sm,
    padding: spacing.sm,
  },
  playBtn: {
    width: 40,
    height: 40,
    borderRadius: radius.full,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  playBtnActive: { backgroundColor: colors.primaryDark },
  playIcon: { color: colors.white, fontSize: 16 },
  body: { flex: 1, gap: 2 },
  bar: {
    height: 6,
    borderRadius: 3,
    backgroundColor: '#D9DDFF',
    overflow: 'hidden',
  },
  barFill: { height: '100%', backgroundColor: colors.primary, borderRadius: 3 },
  times: { flexDirection: 'row', justifyContent: 'space-between' },
  time: { fontSize: font.tiny, color: colors.textSecondary, fontVariant: ['tabular-nums'] },
});
