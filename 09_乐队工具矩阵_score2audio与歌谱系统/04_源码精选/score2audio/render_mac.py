#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mac.py — 用 macOS 自带 General MIDI 音源库把 MIDI 离线渲染成 WAV。

原理
    AVAudioEngine 手动渲染模式(offline) + 每个声部一个 AVAudioUnitSampler，
    音色库取自系统自带的 /System/Library/.../gs_instruments.dls。
    逐块 renderOffline:toBuffer:error:，样本累加后写成 16bit WAV。
    不依赖 fluidsynth / timidity / ffmpeg / Homebrew。

用法
    render_mac.py <in.mid> <out.wav> [--gain 1.0] [--tail 3.0] [--no-normalize]
"""

import os
import sys
import wave

import numpy as np
from Foundation import NSURL
import AVFoundation as AVF

DLS = "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls"
SR = 44100
MAXF = 512            # 每块帧数；越小事件时间越精确
PREROLL = 0.10        # 起播前的静音预热，避免首音被吞
MELODIC_MSB = 0x79    # kAUSampler_DefaultMelodicBankMSB
PERC_MSB = 0x78       # kAUSampler_DefaultPercussionBankMSB
DRUM_CH = 9


def _sec(ticks, tpb, tempo):
    """tempo 为 MIDI 的微秒/四分音符；秒 = tick / tpb * (tempo / 1e6)"""
    return ticks / tpb * (tempo / 1_000_000.0)


def render(midi_path, wav_path, gain=1.0, tail=3.0, normalize=True, verbose=True):
    from midi_io import read_midi

    if not os.path.exists(DLS):
        raise FileNotFoundError(
            f"系统 MIDI 音色库缺失: {DLS}\n本机可能未安装完整 CoreAudio 组件。"
        )
    mid = read_midi(midi_path)
    tpb, tempo = mid["tpb"], mid["tempo"]
    tracks = [t for t in mid["tracks"] if t["notes"]]
    if not tracks:
        raise ValueError("MIDI 中没有音符")

    fmt = AVF.AVAudioFormat.alloc().initStandardFormatWithSampleRate_channels_(SR, 2)
    eng = AVF.AVAudioEngine.alloc().init()
    ok, err = eng.enableManualRenderingMode_format_maximumFrameCount_error_(0, fmt, MAXF, None)
    if not ok:
        raise RuntimeError(f"无法启用离线渲染模式: {err}")

    bank_url = NSURL.fileURLWithPath_(DLS)
    samplers = []
    end_frame = 0
    events = []          # (frame, kind, sampler_index, pitch, vel)  kind: 1=on 0=off

    for idx, tr in enumerate(tracks):
        smp = AVF.AVAudioUnitSampler.alloc().init()
        eng.attachNode_(smp)
        eng.connect_to_format_(smp, eng.mainMixerNode(), fmt)
        if tr["drum"]:
            res = smp.loadSoundBankInstrumentAtURL_program_bankMSB_bankLSB_error_(
                bank_url, 0, PERC_MSB, 0, None)
        else:
            res = smp.loadSoundBankInstrumentAtURL_program_bankMSB_bankLSB_error_(
                bank_url, tr["program"], MELODIC_MSB, 0, None)
        if isinstance(res, tuple):
            ok2, err2 = res
            if not ok2:
                raise RuntimeError(f"[{tr['name']}] 音色 GM#{tr['program']} 加载失败: {err2}")
        samplers.append(smp)

        ch = DRUM_CH if tr["drum"] else 0
        for start, dur, pitch, vel in tr["notes"]:
            f0 = int(round(_sec(start, tpb, tempo) * SR)) + int(PREROLL * SR)
            f1 = int(round(_sec(start + dur, tpb, tempo) * SR)) + int(PREROLL * SR)
            events.append((f0, 1, idx, pitch, int(vel), ch))
            events.append((f1, 0, idx, pitch, 0, ch))
            end_frame = max(end_frame, f1)

    events.sort(key=lambda e: (e[0], e[1]))
    total = end_frame + int(tail * SR)

    if verbose:
        print(f"  调性/速度: tempo={round(60_000_000 / tempo, 1)} BPM  "
              f"拍号={mid['timesig'][0]}/{mid['timesig'][1]}  tpb={tpb}")
        for idx, tr in enumerate(tracks):
            print(f"  声部{idx + 1} [{tr['name']}] GM#{tr['program']}"
                  f"{' 打击乐' if tr['drum'] else ''} 音数={len(tr['notes'])}")
        print(f"  总时长 ≈ {total / SR:.2f}s  事件数={len(events)}")

    ok, err = eng.startAndReturnError_(None)
    if not ok:
        raise RuntimeError(f"音频引擎启动失败: {err}")

    buf = AVF.AVAudioPCMBuffer.alloc().initWithPCMFormat_frameCapacity_(fmt, MAXF)
    left, right = [], []
    pos, ei = 0, 0
    while pos < total:
        while ei < len(events) and events[ei][0] <= pos:
            _, kind, idx, pitch, vel, ch = events[ei]
            st = (0x90 if kind else 0x80) | ch
            samplers[idx].sendMIDIEvent_data1_data2_(st, pitch, vel)
            ei += 1
        n = min(MAXF, total - pos)
        if ei < len(events):
            delta = events[ei][0] - pos
            if 0 < delta < n:
                n = delta
        if n <= 0:
            continue
        # 注意：pyobjc 对 renderOffline_toBuffer_error_ 的桥接恒返回 (0, None)，
        # 即使渲染成功。因此改用 manualRenderingSampleTime 是否推进来判定。
        prev_time = int(eng.manualRenderingSampleTime())
        eng.renderOffline_toBuffer_error_(n, buf, None)
        if int(eng.manualRenderingSampleTime()) <= prev_time:
            raise RuntimeError(f"离线渲染在第 {pos} 帧停止推进")
        got = int(buf.frameLength())
        if got <= 0:
            break
        p = buf.floatChannelData()
        left.append(np.frombuffer(p[0].as_buffer(got), dtype=np.float32).copy())
        right.append(np.frombuffer(p[1].as_buffer(got), dtype=np.float32).copy())
        pos += got

    L = np.concatenate(left) if left else np.zeros(1, np.float32)
    R = np.concatenate(right) if right else np.zeros(1, np.float32)
    peak_raw = float(max(np.abs(L).max(), np.abs(R).max()))
    if peak_raw < 1e-6:
        raise RuntimeError("渲染结果全为静音：音色库未命中或采样器未就绪")

    if gain != 1.0:
        L *= gain
        R *= gain
    if normalize and peak_raw > 0:
        k = 0.89 / (peak_raw * gain)
        L *= k
        R *= k

    # 收尾淡出，避免截断爆音
    fade = min(int(0.05 * SR), len(L))
    if fade > 1:
        ramp = np.linspace(1.0, 0.0, fade, dtype=np.float32)
        L[-fade:] *= ramp
        R[-fade:] *= ramp

    inter = np.empty(len(L) * 2, dtype=np.float32)
    inter[0::2] = L
    inter[1::2] = R
    pcm = np.clip(inter, -1.0, 1.0)
    pcm = (pcm * 32767.0).astype("<i2")

    os.makedirs(os.path.dirname(os.path.abspath(wav_path)), exist_ok=True)
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    rms = float(np.sqrt((pcm.astype(np.float32) / 32768.0) ** 2).mean())
    return {
        "wav": os.path.abspath(wav_path),
        "seconds": round(len(L) / SR, 2),
        "peak_raw": round(peak_raw, 4),
        "rms": round(rms, 5),
        "tracks": len(tracks),
        "size_kb": round(os.path.getsize(wav_path) / 1024, 1),
    }


def main():
    a = sys.argv[1:]
    gain, tail, norm = 1.0, 3.0, True
    if "--gain" in a:
        gain = float(a[a.index("--gain") + 1])
    if "--tail" in a:
        tail = float(a[a.index("--tail") + 1])
    if "--no-normalize" in a:
        norm = False
    pos = [x for x in a if not x.startswith("--") and not _is_num(x)]
    if len(pos) < 2:
        print(__doc__)
        sys.exit(2)
    info = render(pos[0], pos[1], gain=gain, tail=tail, normalize=norm)
    print(f"-> {info['wav']}  {info['seconds']}s  {info['size_kb']}KB  "
          f"峰值(归一前) {info['peak_raw']}")


def _is_num(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    main()
