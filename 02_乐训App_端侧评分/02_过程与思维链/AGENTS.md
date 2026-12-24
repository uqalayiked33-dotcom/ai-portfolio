# 乐训（LeTrain）项目说明

## 项目根目录与信息源（与所有协作 agent 对齐）
- **唯一真实路径（绝对）**：`~/Desktop/乐训`。所有产物（代码、文档、配置）都在此目录内，不要散落到其他位置。
- **协作平台（独立平级项目）**：`~/Desktop/协作平台/workbench`（多 agent 协作工作台仓库）。本目录与协作平台**平级、互不包含**（各自独立 .git），以此防止仓库互相污染；两项目通过 `WORKBENCH_ALLOW_ROOTS=~/Desktop/乐训` 授权工作台跨目录操作本目录，逻辑联动、物理分离。
- **跨项目共享黑板**：`协作平台/workbench/context/STATUS.md`（两项目进度/决策/阻塞唯一事实源）；本项目的变更同步到该文件，供各 agent 对齐。
- **项目内跨 agent 交换日志**：`comms/EXCHANGE.md`（仅本地、gitignore）——本项目所有 agent（opencode / workbuddy / dsh / hermes）把「用户指令 → 自身回复」追加到这里；各 agent 开工前读最新段互相对齐，无需人工转述。DSH 预设已配置自动写；工作台流水线每个 stage 结束自动写；opencode 亦追加。
- **DSH 工作区**：已注册为「乐训」并指向本目录；DSH 会话请选该工作区，agent 选「乐训开发助手」。
- **工作台（opencode/workbuddy/hermes/dsh）**：任务文件以绝对路径 `workdir: ~/Desktop/乐训` 引用本目录，由 `WORKBENCH_ALLOW_ROOTS` 放行；运行产物只写这里。
- **权威需求源**：`docs/设计要求.md`（产品定义、评分体系、范围红线，v0.2）——任何需求类判断以此为准。
- **构建计划**：`PLAN.md`（由 `docs/设计要求.md` + 8 个 `.dsh/skills/` 派生，里程碑 M1→M4 与验收标准以此为准）。
- 改动前先读上述两份文档；涉及需求变更先在 `docs/设计要求.md` 补变更记录，再改 PLAN.md。

## 这是什么
乐器训练 / 节奏训练 Web/PWA 应用：用户跟着节拍器演奏或拍打 → 录音 → 端侧分析 → 四维评分（0-100）→ 模板评语与改进计划 → 本地存档回看。目标用户在中国，免上架分发：安卓 Capacitor APK 直装（主渠道），iOS 用 PWA「添加到主屏幕」。

## 技术形态（已锁定，勿偏离）
- 单一 Web 代码库，静态 PWA（manifest + Service Worker），离线可用，零服务器、零 API 费
- 分析引擎：端侧信号处理。aubio WASM 本地内置（当前未就位，M1 用纯 JS 兜底，M3 换 aubio）；评分来自确定性数学，禁止用大模型算分
- 双模式：A 默认免费离线评分 + 模板评语；B 可选 GLM-4-Flash 云函数评语（默认关，境内云托管）
- 网络：禁 Supabase/Google/Firebase，默认零云依赖；录音解码为 WAV/PCM 后再分析
- 评分四维：音准/节奏/速度/完整性，各 0-100 权重制，阈值集中在 data/weights.json

## 模块地图（对齐 .dsh/skills/ 8 个领域）
- src/theory/     ← music-theory：频率↔音名(A4=440)、MIDI、音程/音阶/和弦、拍号
- src/rhythm/     ← rhythm-training：节拍器(BPM/拍号)、跟拍检测、节奏型、难度分级
- src/recording/  ← recording-upload：getUserMedia、MediaRecorder、WAV/PCM 解码、存档
- src/analysis/   ← audio-analysis：特征提取(音高/BPM/onset/包络)，vendor/aubio.wasm
- src/scoring/    ← scoring-evaluation：四维权重/JSON schema、模板评语、模式B开关
- src/instrument/ ← instrument-training（M2 用）：乐器分类、专项练习、任务模板
- src/cloud/      ← chinese-network-backend（M4 用）：GLM-4 代理，默认不启用
- src/pwa/        ← web-pwa：SW 注册、IndexedDB、安装提示、手机适配
- data/           ← 模板评语 JSON、权重阈值、练习曲库
- tests/          ← node:assert 单测（无第三方框架）

## 领域规格源
每个模块的详细实现规范见工作目录下 `.dsh/skills/<name>/SKILL.md`，动手前先读对应文件。

## 当前进度
- M1 节奏训练 MVP：已完成并验证（theory/scoring 单测全绿、零外联 CDN、语法干净）
- 总计划：PLAN.md（里程碑 M1→M4 与任务验收标准，以此为准）
- 下一步：M2 音准训练 → M3 PWA 完整化 + Capacitor APK → M4 可选云评语

## 开发规则
- 用中文回复与注释；保持现有代码风格，最小化改动
- 评分逻辑必须是确定性数学；特征层（aubio/信号处理）属近似，验收以容差为准
- 禁止运行时外联 CDN/云服务；第三方库尽量本地内置
- 涉及录音分析：先解码为 WAV/PCM；getUserMedia 需 https + 用户手势触发
- 改动后必须跑相关单测：`node tests/run.js`、`node tests/scoring.test.js`，并对新增 .js 跑 `node --check`
- 关键决策追加到 context/DECISIONS.md
