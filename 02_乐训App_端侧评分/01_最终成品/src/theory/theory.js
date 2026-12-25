// src/theory/theory.js
// 乐训 music-theory 基础库（ES module，浏览器/Node 通用）
// 约定：A4 = 440Hz，MIDI 69。十二平均律。

export const A4_FREQ = 440;
export const A4_MIDI = 69;

export const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

// 频率 → MIDI 音高编号（浮点）
export function freqToMidiFloat(freq) {
  return A4_MIDI + 12 * Math.log2(freq / A4_FREQ);
}

// 频率 → 最近 MIDI 编号（整数）
export function freqToMidi(freq) {
  return Math.round(freqToMidiFloat(freq));
}

// 频率 → 音名（如 "A4"），就近取整
export function freqToNote(freq) {
  return midiToNote(freqToMidi(freq));
}

// MIDI 编号 → 频率
export function midiToFreq(midi) {
  return A4_FREQ * Math.pow(2, (midi - A4_MIDI) / 12);
}

// MIDI 编号 → 音名（含八度），如 69 → "A4"
export function midiToNote(midi) {
  const name = NOTE_NAMES[((midi % 12) + 12) % 12];
  const octave = Math.floor(midi / 12) - 1;
  return name + octave;
}

// 音名 → MIDI 编号，支持可选八度（默认 4），如 "A4" → 69, "C" → 60
export function noteToMidi(note) {
  const m = /^([A-G])(#|b)?(-?\d+)?$/.exec(note.trim());
  if (!m) throw new Error("非法音名: " + note);
  let idx = NOTE_NAMES.indexOf(m[1]);
  if (m[2] === "#") idx += 1;
  else if (m[2] === "b") idx -= 1;
  const octave = m[3] !== undefined ? parseInt(m[3], 10) : 4;
  return idx + (octave + 1) * 12;
}

// 音名 → 频率
export function noteToFreq(note) {
  return midiToFreq(noteToMidi(note));
}

// 音程（半音数）计算：从根音到目标音
export function intervalSemitones(fromNote, toNote) {
  return noteToMidi(toNote) - noteToMidi(fromNote);
}

// 频率 → 音分（cents），相对参考频率 refFreq（默认 A4=440Hz）。
// cents = 1200 * log2(freq / ref)。freq===ref → 0；高八度 → +1200。
// 用于音准维度评分：实际基频偏离目标音的 cents 数（|cents|≤5 为满分区间）。
export function frequencyToCents(freqHz, refFreq = A4_FREQ) {
  if (!(freqHz > 0) || !(refFreq > 0)) return 0;
  return 1200 * Math.log2(freqHz / refFreq);
}

// 构造自然/指定音阶，root 为音名，mode 为音阶类型（默认 major）
const SCALE_STEPS = {
  major: [0, 2, 4, 5, 7, 9, 11],
  natural_minor: [0, 2, 3, 5, 7, 8, 10],
  harmonic_minor: [0, 2, 3, 5, 7, 8, 11],
  minor: [0, 2, 3, 5, 7, 8, 10],
  dorian: [0, 2, 3, 5, 7, 9, 10],
  pentatonic_major: [0, 2, 4, 7, 9],
  pentatonic_minor: [0, 3, 5, 7, 10],
};

export function buildScale(root, mode = "major", octave = 4) {
  const steps = SCALE_STEPS[mode];
  if (!steps) throw new Error("未知音阶类型: " + mode);
  const base = noteToMidi(root + octave);
  return steps.map((s) => midiToNote(base + s));
}

// 构造三和弦/七和弦，quality: major/minor/dim/aug/maj7/min7/dom7
export function buildChord(root, quality = "major", octave = 4) {
  const voicings = {
    major: [0, 4, 7],
    minor: [0, 3, 7],
    dim: [0, 3, 6],
    aug: [0, 4, 8],
    sus2: [0, 2, 7],
    sus4: [0, 5, 7],
    maj7: [0, 4, 7, 11],
    min7: [0, 3, 7, 10],
    dom7: [0, 4, 7, 10],
  };
  const intervals = voicings[quality];
  if (!intervals) throw new Error("未知和弦性质: " + quality);
  const base = noteToMidi(root + octave);
  return intervals.map((s) => midiToNote(base + s));
}

// 拍号解析：返回 {numerator, denominator, beatsPerBar, beatUnit}
// 简单拍：beatsPerBar = numerator；复合拍（分母是 8 且分子为 3 的倍数）→ 每小节以附点四分为单位的拍数 = numerator/3
export function parseTimeSignature(sig) {
  const m = /^(\d+)\/(\d+)$/.exec(sig.trim());
  if (!m) throw new Error("非法拍号: " + sig);
  const numerator = parseInt(m[1], 10);
  const denominator = parseInt(m[2], 10);
  if (numerator <= 0 || denominator <= 0) throw new Error("拍号分量必须为正: " + sig);
  let beatsPerBar;
  if (denominator === 8 && numerator % 3 === 0) {
    beatsPerBar = numerator / 3; // 复合拍：6/8→2, 9/8→3
  } else {
    beatsPerBar = numerator;
  }
  return { numerator, denominator, beatsPerBar, beatUnit: denominator };
}
