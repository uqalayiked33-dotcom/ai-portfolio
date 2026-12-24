#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""midi_io.py — 极简标准 MIDI 文件(SMF)读取器，返回音符事件。零第三方依赖。"""

import struct


def _varlen(d, i):
    n = 0
    while True:
        c = d[i]
        i += 1
        n = (n << 7) | (c & 0x7F)
        if not (c & 0x80):
            return n, i


def read_midi(path):
    d = open(path, "rb").read()
    if d[:4] != b"MThd":
        raise ValueError("不是标准 MIDI 文件")
    fmt, ntrks, tpb = struct.unpack(">HHH", d[8:14])
    i = 14
    tempo = 500000
    timesig = (4, 4)
    out_tracks = []

    while i + 8 <= len(d) and d[i:i + 4] == b"MTrk":
        ln = struct.unpack(">I", d[i + 4:i + 8])[0]
        i += 8
        end = i + ln
        t = 0
        running = None
        name = ""
        channel = None
        program = 0
        notes = []
        active = {}

        while i < end:
            dt, i = _varlen(d, i)
            t += dt
            st = d[i]
            if st & 0x80:
                i += 1
            else:
                if running is None:
                    raise ValueError("MIDI 运行状态错误")
                st = running

            if st == 0xFF:
                mt = d[i]
                i += 1
                ln2, i = _varlen(d, i)
                data = d[i:i + ln2]
                i += ln2
                if mt == 0x51:
                    tempo = int.from_bytes(data, "big")
                elif mt == 0x58:
                    timesig = (data[0], 1 << data[1])
                elif mt == 0x03:
                    name = data.decode("utf-8", "replace")
                running = None
                continue

            if st in (0xF0, 0xF7):
                ln2, i = _varlen(d, i)
                i += ln2
                running = None
                continue

            running = st
            hi = st & 0xF0
            ch = st & 0x0F
            if channel is None:
                channel = ch

            if hi == 0x90:
                p, v = d[i], d[i + 1]
                i += 2
                if v == 0:
                    k = (ch, p)
                    if k in active:
                        s, vv = active.pop(k)
                        notes.append((s, t - s, p, vv))
                else:
                    active[(ch, p)] = (t, v)
            elif hi == 0x80:
                p = d[i]
                i += 2
                k = (ch, p)
                if k in active:
                    s, vv = active.pop(k)
                    notes.append((s, t - s, p, vv))
            elif hi == 0xC0:
                program = d[i]
                i += 1
            elif hi in (0xA0, 0xB0, 0xE0):
                i += 2
            elif hi == 0xD0:
                i += 1
            else:
                raise ValueError(f"未知状态字节 0x{st:02X}")

        i = end
        for (ch, p), (s, vv) in active.items():
            notes.append((s, t - s, p, vv))
        if name == "conductor":
            continue
        out_tracks.append({
            "name": name or f"track{len(out_tracks) + 1}",
            "channel": 9 if (channel == 9) else (channel if channel is not None else 0),
            "program": program,
            "drum": channel == 9,
            "notes": sorted(notes),
        })

    return {"format": fmt, "tpb": tpb, "tempo": tempo, "timesig": timesig, "tracks": out_tracks}
