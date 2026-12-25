# 关键决策（DECISIONS）

- [M1 T2/T3/T6 第二批] metronome.js 采用 Web Audio 前瞻调度（25ms 唤醒、100ms 预排）以将音频/视觉同步误差控制在 <50ms；recorder.js 用 decodeAudioData 解码录音为 Float32 PCM 并附 encodeWav 封装；db.js 直接以 Blob 形式存录音进 IndexedDB（原生支持），录音 MIME 优先 m4a 再 opus/webm。
- [M1 T4/T5 第三批] aubio WASM 本地内置失败（jsdelivr/unpkg/gh 各候选源均 404），features.js 改用纯 JS 兜底（能量包络 + 半波整流差分 ODF + 抛物线插值 + 自相关 BPM），保持 extractFeatures(pcm,{sampleRate})→{onsets,bpm,envelope} 签名，M3 再换内置 aubio；评分层为确定性数学（rhythm 容忍差 40ms 每超 1ms 扣 1 分、speed 来自 BPM 方差 k=2、completeness 来自网格窗口命中率），pitch 维度留 null，聚合对三已评维度按权重归一化。
- [2026-08-27] [迁移] 乐训迁入协作平台二级：新绝对路径 `~/Desktop/协作平台/workbench/projects/乐训`（原 `~/Desktop/节奏感`）；任务 workdir 用相对 `projects/乐训`，无需 WORKBENCH_ALLOW_ROOTS。
- [2026-08-27] [迁移·再调整] 乐训独立归置回 `~/Desktop/乐训`，与协作平台平级；经 `WORKBENCH_ALLOW_ROOTS` 与工作台联动，不嵌入其仓库。
- [2026-08-27] [归置] 两项目独立平级、物理分离（协作平台=~/Desktop/协作平台/workbench，乐训=~/Desktop/乐训），各自独立 .git 防污染；逻辑联动仅经 context/STATUS.md 共享黑板，经 WORKBENCH_ALLOW_ROOTS 跨目录操作。
- [2026-12-25] [ADR-DSP-001] 正式收口为“零外部 CDN 依赖的纯端侧确定性 DSP 引擎（含 ODF 节奏 + 自相关基频）”：音频分析与打分全程在端侧纯 JS 确定性执行（AI 不参与实时打分），新增 YIN 简化法（差分函数 + 累积均值归一化差分 + 抛物线插值）`detectPitch(pcm, sampleRate)` 以输出 `{ freqHz, midi, noteName, centsOff, confidence }`，静音或低置信度返回 `null`；评分聚合在 `pitched` 模式下支持可选的 `pitch` 音准分计算，无有效单音时优雅降级按三已评维度权重归一化，保持向后兼容。
