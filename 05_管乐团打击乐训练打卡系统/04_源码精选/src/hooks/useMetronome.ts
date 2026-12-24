import { useCallback, useEffect, useRef, useState } from 'react';
import { useAudioPlayer } from 'expo-audio';

const LOOKAHEAD_MS = 150;
const SCHEDULE_MS = 25;

export function useMetronome(initialBpm = 60) {
  const [bpm, setBpm] = useState(initialBpm);
  const [beatsPerBar, setBeatsPerBar] = useState(4);
  const [running, setRunning] = useState(false);

  const bpmRef = useRef(bpm);
  const beatsRef = useRef(beatsPerBar);
  bpmRef.current = bpm;
  beatsRef.current = beatsPerBar;

  const tickPlayer = useAudioPlayer(require('../../assets/sounds/tick.wav'));
  const accentPlayer = useAudioPlayer(require('../../assets/sounds/tick-accent.wav'));

  const playTick = useCallback(
    (accent: boolean) => {
      const p = accent ? accentPlayer : tickPlayer;
      p.seekTo(0);
      p.play();
    },
    [tickPlayer, accentPlayer],
  );

  useEffect(() => {
    if (!running) return;
    let nextTime = 0;
    let beat = 0;
    const id = setInterval(() => {
      const now = Date.now();
      if (nextTime === 0) nextTime = now + 120;
      while (nextTime < now + LOOKAHEAD_MS) {
        playTick(beat % beatsRef.current === 0);
        beat += 1;
        nextTime += 60000 / bpmRef.current;
      }
    }, SCHEDULE_MS);
    return () => clearInterval(id);
  }, [running, playTick]);

  const stop = useCallback(() => setRunning(false), []);

  return {
    bpm,
    setBpm,
    beatsPerBar,
    setBeatsPerBar,
    running,
    setRunning,
    stop,
  };
}
