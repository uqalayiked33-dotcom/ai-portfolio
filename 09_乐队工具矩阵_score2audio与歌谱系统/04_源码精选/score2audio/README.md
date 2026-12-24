# score2audio — 乐谱转音频工具链

把**文本简谱**编译成**多轨 MIDI**，再用 macOS 自带 General MIDI 音源库离线渲染成 **WAV**。
全链路本地运行，不依赖 fluidsynth / timidity / ffmpeg / Homebrew。

## 三个部件

| 文件 | 作用 |
|---|---|
| `jianpu.py` | 简谱解析器 + 标准 MIDI 文件(SMF)写出。零依赖。 |
| `midi_io.py` | 极简 MIDI 读取器，把音符事件还原成 tick 表。零依赖。 |
| `render_mac.py` | `AVAudioEngine` 离线渲染 + `AVAudioUnitSampler` 加载系统音色库 → 16bit WAV。 |

音色库：`/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls`
（General MIDI 128 种音色，含弦乐组、铜管、木管、定音鼓）

## 用法

```bash
PY=~/.workbuddy/binaries/python/envs/default/bin/python

# 1. 简谱 -> 多轨 MIDI（--split 同时导出每个声部的单轨 MIDI）
$PY jianpu.py 谱面.jianpu out/曲名.mid --split out

# 2. MIDI -> WAV
$PY render_mac.py out/曲名.mid out/曲名.wav

# 3. 逐声部分轨渲染
for f in out/曲名_stem_*.mid; do
  $PY render_mac.py "$f" "out/$(basename "$f" .mid).wav"
done
```

## 简谱语法

### 头部（首行）
```
1=C 4/4 ♩=100        # 调号 拍号 速度
```

### 声部行
```
[弦乐:48]            # 乐器名 : GM 音色号（自动分配通道）
[鼓组:0:10]          # 第 3 个参数为 10 → 强制 GM 打击乐通道
```
常用 GM 音色号：41 中提琴 / 42 大提琴 / 43 低音提琴 / 47 定音鼓 / 48 弦乐合奏 /
56 小号 / 57 长号 / 60 圆号 / 68 双簧管 / 71 单簧管 / 73 长笛 / 0 钢琴

### 音符记号

| 记号 | 含义 |
|---|---|
| `1`–`7` | 音级 |
| `0` | 休止 |
| `#4` `b7` | 变化音 |
| `1,` `1,,` | 低一个 / 低两个八度（逗号堆叠） |
| `1'` `1''` | 高一个 / 高两个八度 |
| `3.` | 附点，时值 ×1.5 |
| `3_` `3__` | 减时线，时值 ×0.5 / ×0.25 |
| `3*2` | 直接指定时值（单位：拍） |
| `-` | 独立记号，把前一个音延长一拍 |
| `pp p mp mf f ff` | 独立记号，设定后续力度 |
| `d38` | 打击乐专用：GM 打击乐编号（36 底鼓 / 38 军鼓 / 42 闭镲 / 49 吊镲） |
| `\|` | 小节线，用于拍数校验，不参与时值计算 |

### 示例
```
1=C 4/4 ♩=100

[弦乐:48]   3 3 4 5 | 5 4 3 2 | 1 1 2 3 | 3. 2_ 2 - |
[大提琴:42] 1,*4 | 5,,*4 | 6,,*4 | 5,,*4 |
[定音鼓:47] 1,*1 0*3 | 5,,*1 0*3 | 6,,*1 0*3 | 5,,*1 0*3 |
```

## 内置校验

`jianpu.py` 会逐声部统计总拍数并与拍号对齐，不整除时告警。
`render_mac.py` 渲染完成后检查峰值，全静音会直接报错，避免"跑通了但没声音"。

## 已知限制

- 简谱不含音色信息，"不同器乐"必须由声部标注或配器规则指定。
- 只支持自然大调音级映射；调号给出主音，`1=C` / `1=D` 等均可，小调需用变化音手写。
- 只取首个 tempo / 拍号，不支持中途变速变拍。
- 渲染为"采样回放"，不做演奏表情（颤音、滑音、力度渐变曲线）。

## 环境

- Python: `~/.workbuddy/binaries/python/envs/default/bin/python`
- 依赖: `numpy`、`pyobjc-framework-AVFoundation`、`pyobjc-framework-Cocoa`
- 无 Homebrew 亦可运行（音色库为系统自带）
