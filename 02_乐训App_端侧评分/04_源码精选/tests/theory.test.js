// tests/theory.test.js
// 乐训 music-theory 库确定性单测（node:assert，无第三方框架）
import assert from "node:assert/strict";
import {
  A4_FREQ,
  freqToMidi,
  freqToNote,
  midiToFreq,
  midiToNote,
  noteToMidi,
  noteToFreq,
  intervalSemitones,
  buildScale,
  buildChord,
  parseTimeSignature,
} from "../src/theory/theory.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

console.log("theory 库测试");

test("A4=440Hz → MIDI 69", () => {
  assert.equal(freqToMidi(A4_FREQ), 69);
  assert.equal(midiToFreq(69), A4_FREQ);
});

test("频率↔音名（就近）", () => {
  assert.equal(freqToNote(A4_FREQ), "A4");
  assert.equal(freqToNote(261.6256), "C4"); // C4 ≈ 261.63
  assert.equal(noteToFreq("A4"), A4_FREQ);
});

test("MIDI↔频率 互逆", () => {
  for (const m of [21, 60, 69, 88, 108]) {
    assert.equal(freqToMidi(midiToFreq(m)), m);
  }
});

test("MIDI↔音名", () => {
  assert.equal(midiToNote(60), "C4");
  assert.equal(midiToNote(69), "A4");
  assert.equal(midiToNote(61), "C#4");
  assert.equal(noteToMidi("C4"), 60);
  assert.equal(noteToMidi("A4"), 69);
  assert.equal(noteToMidi("C#4"), 61);
});

test("C4 频率 ≈ 261.6256", () => {
  assert.ok(Math.abs(noteToFreq("C4") - 261.6256) < 0.01);
  assert.ok(Math.abs(noteToFreq("C#4") - 277.1826) < 0.01);
});

test("音程半音数", () => {
  assert.equal(intervalSemitones("C4", "E4"), 4); // 大三度
  assert.equal(intervalSemitones("A4", "A5"), 12);
  assert.equal(intervalSemitones("C4", "C4"), 0);
});

test("大调音阶 C major", () => {
  assert.deepEqual(buildScale("C", "major", 4), [
    "C4", "D4", "E4", "F4", "G4", "A4", "B4",
  ]);
});

test("自然小调 a minor", () => {
  assert.deepEqual(buildScale("A", "natural_minor", 4), [
    "A4", "B4", "C5", "D5", "E5", "F5", "G5",
  ]);
});

test("五声音阶", () => {
  assert.deepEqual(buildScale("C", "pentatonic_major", 4), [
    "C4", "D4", "E4", "G4", "A4",
  ]);
});

test("三和弦 major/minor/dim", () => {
  assert.deepEqual(buildChord("C", "major", 4), ["C4", "E4", "G4"]);
  assert.deepEqual(buildChord("A", "minor", 4), ["A4", "C5", "E5"]);
  assert.deepEqual(buildChord("B", "dim", 4), ["B4", "D5", "F5"]);
});

test("七和弦 maj7/dom7", () => {
  assert.deepEqual(buildChord("C", "maj7", 4), ["C4", "E4", "G4", "B4"]);
  assert.deepEqual(buildChord("G", "dom7", 4), ["G4", "B4", "D5", "F5"]);
});

test("拍号 4/4 → 4 拍", () => {
  const r = parseTimeSignature("4/4");
  assert.equal(r.numerator, 4);
  assert.equal(r.denominator, 4);
  assert.equal(r.beatsPerBar, 4);
  assert.equal(r.beatUnit, 4);
});

test("拍号 3/4 → 3 拍", () => {
  const r = parseTimeSignature("3/4");
  assert.equal(r.numerator, 3);
  assert.equal(r.beatsPerBar, 3);
});

test("拍号 6/8 → 复合 2 拍", () => {
  const r = parseTimeSignature("6/8");
  assert.equal(r.numerator, 6);
  assert.equal(r.denominator, 8);
  assert.equal(r.beatsPerBar, 2);
});

test("非法拍号抛错", () => {
  assert.throws(() => parseTimeSignature("abc"));
  assert.throws(() => parseTimeSignature("4:4"));
});

console.log(`\n全部通过：${passed} 项`);
