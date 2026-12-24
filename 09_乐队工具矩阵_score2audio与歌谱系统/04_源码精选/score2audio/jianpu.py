#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jianpu.py — 简谱解析器 + 标准 MIDI 文件(SMF)写出。零第三方依赖。

谱面语法
========
头部(首行)   1=C 4/4 ♩=100
轨道行       [乐器名:GM音色号]        普通乐器，自动分配通道
             [乐器名:音色号:10]       打击乐，强制 GM 通道 10
音符记号
    1-7        音级            0 = 休止
    #4  b7     变化音
    1,  1,,    低一个 / 低两个八度（逗号堆叠）
    1'  1''    高一个 / 高两个八度
    .          附点，时值 x1.5
    _  __      减时线，时值 x0.5 / x0.25
    *N         直接指定时值（单位：拍），如 *3 表示三拍
    -          独立记号：把前一个音延长一拍
    tr         独立记号：把前一个音展开成颤音（上行邻音，速率默认 TRILL_RATE）
    tr4 tr8 tr16  独立记号：指定颤音速率（每拍几个音）
    pp p mp mf f ff   独立记号：设定后续力度（阶梯式）
    v0-v127    独立记号：直接指定 velocity（用于声部间的精确配比）
    <  >       独立记号：从这里渐强 / 渐弱，到**下一个力度记号**为止做线性插值
    tok^       音符后缀：该音重音（velocity +ACCENT_LIFT）
    d38        打击乐专用：GM 打击乐编号
    |          小节线，仅用于校验拍数，不影响时值

力度写法示例（乐句内起伏）
    1 2 3 < 4 5 6 f 7 | 1' > 7 6 5 p 4 |
    —— 前三音用默认力度；`<` 后 4~6 渐强至 `f`（7 为 f 的起点）；
       `>` 后 7~5 渐弱至 `p`（4 为 p 的起点）。

颤音示例
    1''. tr 0_          —— 把「1'' 附点四分」整体展开为 1''↔2'' 的快速交替，
                           总数时值不变、落在主音上收尾，首音保持原力度。
"""

import re
import struct
import sys
from dataclasses import dataclass, field

TPB = 480                      # ticks per beat
SCALE = [0, 2, 4, 5, 7, 9, 11]  # 音级 1..7 -> 自然大调半音数
KEYMAP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
KSIG = {0: 0, 7: 1, 2: 2, 9: 3, 4: 4, 11: 5, 6: 6, 5: -1, 10: -2, 3: -3, 8: -4, 1: -5}
DYN = {"pp": 40, "p": 56, "mp": 72, "mf": 88, "f": 104, "ff": 120}
BASE_VEL = 90                  # 未标注力度时的默认 velocity
ACCENT_LIFT = 10               # 重音 `^` 的 velocity 提升量
TRILL_RATE = 8                 # 颤音默认速率：每拍 8 个音（32 分音符）
TRILL_SOFT = (0, 2, 4, 7)      # 颤音内部力度衰减 [首音, 末音, 主音, 邻音]

NOTE_RE = re.compile(r"^([#b]?)([1-7])([,\']*)(\.|_+|\*[0-9.]+)?(\^)?$")
REST_RE = re.compile(r"^0([,\']*)(\.|_+|\*[0-9.]+)?$")
DRUM_RE = re.compile(r"^d(\d{1,3})(\.|_+|\*[0-9.]+)?(\^)?$")
HEAD_KEY = re.compile(r"1\s*=\s*([#b]?[A-Ga-g])")
HEAD_TS = re.compile(r"(\d+)\s*/\s*(\d+)")
HEAD_TEMPO = re.compile(r"[♩♪]\s*=\s*(\d+)")
HEAD_OCT = re.compile(r"oct\s*=\s*(-?\d+)")
DYN_VEL_RE = re.compile(r"^v(\d{1,3})$")
TRILL_RE = re.compile(r"^tr(\d{1,2})?$")
TRACK_RE = re.compile(r"^\[([^\]:]+):\s*(\d+)(?:\s*:\s*(\d+))?\s*\]")


@dataclass
class Note:
    start: float      # 拍
    dur: float        # 拍
    pitch: int        # MIDI note number
    vel: int = 90
    accent: bool = False


@dataclass
class Track:
    name: str
    program: int
    channel: int = -1
    drum: bool = False
    notes: list = field(default_factory=list)
    beats: float = 0.0    # 时间轴总拍数（含末尾休止），用于拍数校验


class JianpuError(Exception):
    pass


def _dur(mod: str | None) -> float:
    if mod is None:
        return 1.0
    if mod == ".":
        return 1.5
    if mod.startswith("_"):
        return 0.5 ** len(mod)
    if mod.startswith("*"):
        return float(mod[1:])
    raise JianpuError(f"非法时值标记: {mod}")


def key_to_tonic(tok: str) -> int:
    tok = tok.strip()
    acc = 0
    if tok[0] in "#b":
        acc = 1 if tok[0] == "#" else -1
        tok = tok[1:]
    return KEYMAP[tok.upper()] + acc


def _apply_dynamics(notes: list, dyn_pts: list) -> None:
    """按力度事件表回填每个音的 velocity。

    dyn_pts: [(音符索引, 力度, 渐变起点或 None), ...]，第 0 项恒为初始点。
    某项的「渐变起点」非 None 时，表示从该起点到本项索引之间做线性过渡
    （即 `<` / `>` 写在起点处，本项是该次渐变的**目标力度**）。
    """
    n = len(notes)
    if not n:
        return
    for p in range(len(dyn_pts)):
        i0, v0, _ = dyn_pts[p]
        if p + 1 < len(dyn_pts):
            i1, v1, ramp = dyn_pts[p + 1]
        else:
            i1, v1, ramp = n, v0, None
        i0c, i1c = max(0, min(i0, n)), max(0, min(i1, n))
        if ramp is None:
            # 阶梯段：整段用 v0，不做插值
            for k in range(i0c, i1c):
                notes[k].vel = v0
            continue
        # 渐变段：先铺 v0 到渐变起点，再从起点线性过渡到 v1
        rs = max(i0c, min(ramp, i1c))
        for k in range(i0c, rs):
            notes[k].vel = v0
        span = i1c - rs
        for k in range(rs, i1c):
            if span > 1:
                f = (k - rs) / float(span - 1)
                notes[k].vel = int(round(v0 + (v1 - v0) * f))
            else:
                notes[k].vel = v1
    for x in notes:
        if x.accent:
            x.vel += ACCENT_LIFT
        x.vel = max(1, min(127, x.vel))


def _apply_trills(notes: list, trills: list) -> None:
    """把被标记的音展开成颤音。必须在 _apply_dynamics 之后调用。

    trills: [(音符索引, 上行邻音音高, 速率), ...]
    展开规则：
      - 总时值不变（拍数校验仍成立），音符数 = round(时值 × 速率)，强制取奇数
        以保证**收在主音**上（古典颤音的收束习惯）；
      - 首音 = 主音且保持原力度（起音清楚），中部主音 −4 / 邻音 −7，
        末音 −2，形成自然的衰减收束；
      - 索引从后往前处理，避免前面的展开打乱后面的索引。
    """
    for idx, up, rate in sorted(trills, key=lambda x: -x[0]):
        if idx < 0 or idx >= len(notes):
            continue
        n = notes[idx]
        total = n.dur
        k = max(4, int(round(total * rate)))
        if k % 2 == 0:
            k += 1
        step = total / k
        a0, a1, aM, aU = TRILL_SOFT
        new = []
        for i in range(k):
            if i == 0:
                p, dv = n.pitch, a0
            elif i == k - 1:
                p, dv = n.pitch, a1
            elif i % 2 == 0:
                p, dv = n.pitch, aM
            else:
                p, dv = up, aU
            new.append(Note(n.start + i * step, step, p,
                            max(1, min(127, n.vel - dv))))
        notes[idx:idx + 1] = new


def parse(text: str):
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("#")]

    key, tsig, tempo = "C", (4, 4), 96
    oct_off = 0
    header_seen = False
    tracks: list[Track] = []
    used_ch = set()
    prog_ch = {}
    warnings: list[str] = []
    beat_report: list[str] = []

    for ln in lines:
        if not ln.startswith("["):
            if TRACK_RE.match(ln):
                pass
            k = HEAD_KEY.search(ln)
            if k:
                key = k.group(1)
            t = HEAD_TS.search(ln)
            if t:
                tsig = (int(t.group(1)), int(t.group(2)))
            m = HEAD_TEMPO.search(ln)
            if m:
                tempo = int(m.group(1))
            o = HEAD_OCT.search(ln)
            if o:
                oct_off = int(o.group(1))
            if k or t or m or o:
                header_seen = True
                continue
            raise JianpuError(f"无法识别头部/轨道行: {ln!r}")

        m = TRACK_RE.match(ln)
        if not m:
            raise JianpuError(f"轨道头格式错误: {ln!r}")
        name, prog, chflag = m.group(1), int(m.group(2)), m.group(3)
        body = ln[m.end():]
        drum = (chflag == "10")
        if drum:
            ch = 9
        else:
            # 同音色的多个声部共用一个通道，避免声部数超过 15 个可用通道
            if prog in prog_ch:
                ch = prog_ch[prog]
            else:
                ch = next(c for c in range(16) if c != 9 and c not in used_ch)
                prog_ch[prog] = ch
        used_ch.add(ch)

        tr = Track(name=name, program=prog, channel=ch, drum=drum)
        tonic = key_to_tonic(key)
        t = 0.0
        prev = None
        last_deg = None                   # 前一个音的音级，用于算颤音的上行邻音
        trills = []                       # [(音符索引, 上行邻音音高, 速率), ...]
        cur_vel = BASE_VEL
        ramp_start = None                 # `<` / `>` 所在的音符索引
        dyn_pts = [(0, cur_vel, None)]    # (音符索引, 力度, 渐变起点)
        bar_beats = 0.0
        bar_no = 1
        for tok in body.replace("|", " | ").split():
            if tok == "|":
                bar_beats = 0.0
                bar_no += 1
                continue
            if tok in DYN:
                dyn_pts.append((len(tr.notes), DYN[tok], ramp_start))
                ramp_start = None
                cur_vel = DYN[tok]
                continue
            mv = DYN_VEL_RE.match(tok)
            if mv:
                v = max(1, min(127, int(mv.group(1))))
                dyn_pts.append((len(tr.notes), v, ramp_start))
                ramp_start = None
                cur_vel = v
                continue
            if tok in ("<", ">"):
                ramp_start = len(tr.notes)
                continue
            if tok == "-":
                if prev is None:
                    raise JianpuError(f"[{name}] 出现无前音的延音线 '-'")
                prev.dur += 1.0
                t += 1.0
                bar_beats += 1.0
                continue

            tm = TRILL_RE.match(tok)
            if tm:
                if prev is None or last_deg is None:
                    raise JianpuError(f"[{name}] 出现无前音的颤音记号 {tok!r}")
                rate = int(tm.group(1)) if tm.group(1) else TRILL_RATE
                # 上行邻音按调式音阶推：7 的上邻要跨八度回到 1'
                up = (SCALE[0] + 12 - SCALE[6]) if last_deg == 7 else \
                     (SCALE[last_deg] - SCALE[last_deg - 1])
                trills.append((len(tr.notes) - 1, prev.pitch + up, rate))
                continue

            # 休止符必须先于打击乐判断：打击乐行同样需要休止
            # （原顺序下 `0_` 会掉进 DRUM_RE 分支并报「打击乐记谱无效」）
            rm = REST_RE.match(tok)
            if rm:
                d = _dur(rm.group(2))
                t += d
                bar_beats += d
                prev = None
                last_deg = None
                continue

            if tr.drum:
                dm = DRUM_RE.match(tok)
                if not dm:
                    raise JianpuError(f"[{name}] 打击乐记谱无效: {tok!r}")
                d = _dur(dm.group(2))
                tr.notes.append(Note(t, d, int(dm.group(1)), cur_vel, bool(dm.group(3))))
                t += d
                bar_beats += d
                prev = tr.notes[-1]
                continue

            nm = NOTE_RE.match(tok)
            if not nm:
                raise JianpuError(f"[{name}] 无法解析记号: {tok!r}")
            acc, deg, octs, mod = nm.group(1), int(nm.group(2)), nm.group(3), nm.group(4)
            d = _dur(mod)
            semi = tonic + SCALE[deg - 1] + (1 if acc == "#" else -1 if acc == "b" else 0)
            oct_shift = octs.count("\'") - octs.count(",")
            pitch = 60 + semi + 12 * (oct_shift + oct_off)
            if not 0 <= pitch <= 127:
                raise JianpuError(f"[{name}] 音高越界: {tok!r} -> {pitch}")
            tr.notes.append(Note(t, d, pitch, cur_vel, bool(nm.group(5))))
            t += d
            bar_beats += d
            prev = tr.notes[-1]
            last_deg = deg

        _apply_dynamics(tr.notes, dyn_pts)
        _apply_trills(tr.notes, trills)
        tr.beats = t
        if ramp_start is not None:
            warnings.append(f"[{name}] 末尾的 < / > 之后没有力度记号，渐变未生效")

        tracks.append(tr)
        nb = tsig[0]
        last_end = tr.notes[-1].start + tr.notes[-1].dur if tr.notes else 0.0
        if abs(last_end - t) > 1e-6:
            warnings.append(
                f"[{tr.name}] 末尾有 {t - last_end:.2f} 拍休止未计入（谱面最后一个记号不是音）"
            )
        beat_report.append(
            f"  [{name:6s}] 总拍数 {t:6.2f} = {t/nb:5.2f} 小节 | 音数 {len(tr.notes)}"
        )

    if not header_seen:
        warnings.append("未找到头部，使用默认 1=C 4/4 ♩=96")
    if not tracks:
        raise JianpuError("谱面中没有轨道")

    # 拍数校验（用时间轴总拍数，能抓到"末尾漏写休止"）
    beats_per_bar = tsig[0]
    for tr in tracks:
        last_end = tr.notes[-1].start + tr.notes[-1].dur if tr.notes else 0.0
        tot = max(tr.beats, last_end)
        if abs(tot / beats_per_bar - round(tot / beats_per_bar)) > 1e-6:
            warnings.append(
                f"[{tr.name}] 总拍数 {tot:.2f} 不是 {beats_per_bar} 的整数倍，请检查时值"
            )

    meta = {
        "key": key,
        "tonic": key_to_tonic(key),
        "timesig": tsig,
        "oct": oct_off,
        "tempo": tempo,
        "report": beat_report,
        "warnings": warnings,
    }
    return meta, tracks


def write_midi(path: str, meta: dict, tracks: list[Track]) -> None:
    tpb = TPB
    ntrks = len(tracks) + 1
    out = bytearray(b"MThd" + struct.pack(">IHHH", 6, 1, ntrks, tpb))

    # --- conductor track ---
    ev = bytearray()
    num, den = meta["timesig"]
    ev += b"\x00\xff\x58\x04" + struct.pack(">BBBB", num, den.bit_length() - 1, 24, 8)
    ev += b"\x00\xff\x59\x02" + struct.pack(">bB", KSIG.get(meta["tonic"] % 12, 0), 0)
    us = int(60000000 / meta["tempo"])
    ev += b"\x00\xff\x51\x03" + struct.pack(">I", us)[1:]
    nm = "conductor".encode()
    ev += b"\x00\xff\x03" + bytes([len(nm)]) + nm
    ev += b"\x00\xff\x2f\x00"
    out += _track_chunk(ev)

    for tr in tracks:
        ev = bytearray()
        nm = tr.name.encode("utf-8")
        ev += b"\x00\xff\x03" + _varlen(len(nm)) + nm
        ev += bytes([0, 0xC0 | tr.channel, tr.program & 0x7F])
        evs = []
        for n in tr.notes:
            s = int(round(n.start * tpb))
            e = int(round((n.start + n.dur) * tpb))
            evs.append((s, 1, n.pitch, max(1, min(127, n.vel))))
            evs.append((e, 0, n.pitch, 0))
        evs.sort(key=lambda x: (x[0], x[1]))
        last = 0
        for tick, kind, pitch, vel in evs:
            ev += _varlen(tick - last)
            last = tick
            if kind:
                ev += bytes([0x90 | tr.channel, pitch, vel])
            else:
                ev += bytes([0x80 | tr.channel, pitch, 0])
        ev += b"\x00\xff\x2f\x00"
        out += _track_chunk(ev)

    with open(path, "wb") as f:
        f.write(bytes(out))


def _varlen(n: int) -> bytes:
    if n < 0:
        raise ValueError("负的 delta time")
    buf = [n & 0x7F]
    n >>= 7
    while n:
        buf.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(buf))


def _track_chunk(ev: bytes) -> bytes:
    return b"MTrk" + struct.pack(">I", len(ev)) + ev


def main():
    if len(sys.argv) < 3:
        print("用法: jianpu.py <score.jianpu> <out.mid> [--split 输出目录]")
        sys.exit(2)
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8").read()
    meta, tracks = parse(text)
    write_midi(dst, meta, tracks)

    print(f"调性 1={meta['key']}  拍号 {meta['timesig'][0]}/{meta['timesig'][1]}  速度 ♩={meta['tempo']}"
          f"  八度偏移 oct={meta.get('oct', 0)}")
    for i, tr in enumerate(tracks, 1):
        print(f"  轨{i} [{tr.name}] GM#{tr.program} ch{tr.channel + 1}"
              f"{' (打击乐)' if tr.drum else ''} 音数={len(tr.notes)}")
    print("\n".join(meta["report"]))
    for w in meta["warnings"]:
        print("  ! " + w)
    print(f"\n-> {dst}")

    if "--split" in sys.argv:
        import os
        outdir = sys.argv[sys.argv.index("--split") + 1]
        os.makedirs(outdir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(dst))[0]
        for tr in tracks:
            p = os.path.join(outdir, f"{stem}_stem_{tr.name}.mid")
            write_midi(p, meta, [tr])
            print(f"-> {p}")


if __name__ == "__main__":
    main()
