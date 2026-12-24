# 乐训（LeTrain）制作计划

> 需求权威来源：`docs/设计要求.md`（v0.2，产品定义与评分体系）；本文件为其派生的施工图，冲突以设计要求.md 为准。
> 角色：架构规划师（Planner）。本文件为施工图总纲，不写实现代码。
> 修订记录：依据审查反馈修复——(1) 新增 T0 补齐 music-theory 领域空洞并修正依赖；(2) 澄清 GLM-4 与境内云约束，消除自相矛盾；(3) 量化 T5/T7 验收阈值；(4) 锁定 aubio WASM 本地内置+SW 缓存；(5) 收紧「确定性」口径为「仅评分层」；(6) T12 去除 chinese-network-backend 误标签；(7) 依赖全部改用显式 T* 编号。

## 1. 产品形态总述

单一 Web 代码库（PWA）覆盖三端分发：
- **Web/PWA**：手机浏览器可安装、可离线（manifest + Service Worker），免上架分发，为主形态。
- **安卓**：Capacitor 打包成 APK 直装（主分发渠道，绕过应用商店）。
- **iOS**：不打包，引导「添加到主屏幕」伪装成 App（PWA）。
- **桌面**：临时忽略，不单独投入。

核心原则：**端侧评分**。Web Audio + 本地内置 aubio.js WASM 提取特征，评分由确定性数学得出；零服务器、零 API 费。仅**可选**接 智谱 GLM-4-Flash（境内合规模型）云函数让评语更自然（默认关，且云函数须托管于境内允许云）。目标用户在中国，默认零云依赖，禁用 Supabase/Google/Firebase。

## 2. 模块/目录划分（对齐 8 个 skill 领域）

```
乐训/
├── index.html
├── manifest.webmanifest          # web-pwa
├── sw.js                         # web-pwa: 离线缓存（含 aubio WASM 与 data/）
├── capacitor.config.ts           # web-pwa: 安卓 APK 打包配置
├── src/
│   ├── pwa/                      # web-pwa: SW 注册、安装提示、手机适配、IndexedDB 封装
│   ├── recording/                # recording-upload: getUserMedia、MediaRecorder、WAV/PCM 解码、本地存档
│   ├── analysis/                 # audio-analysis: 特征提取(音高/BPM/onset/包络)
│   │   └── vendor/aubio.wasm     # 本地内置，禁止 CDN 拉取
│   ├── scoring/                  # scoring-evaluation: 四维权重/JSON schema、模板评语 + 模式B开关
│   ├── rhythm/                   # rhythm-training: 节拍器、跟拍检测、节奏型练习、难度分级
│   ├── instrument/               # instrument-training: 乐器分类、专项练习、任务模板、训练计划
│   ├── theory/                   # music-theory: 频率↔音名(A4=440)、MIDI、音程/音阶和弦、拍号
│   └── cloud/                    # chinese-network-backend: 可选 GLM-4 代理、合规/HTTPS
├── data/                         # 模板评语 JSON、维度权重配置(含阈值)、练习曲库
└── tests/                        # 各模块确定性单测
```

依赖方向：`recording → analysis → scoring`；`rhythm`/`instrument` 依赖 `theory` 与 `scoring`；`cloud` 仅被 `scoring` 在模式 B 调用；`pwa` 负责壳与存储。

## 3. 里程碑 M1→M4

- **M1 节奏训练 MVP**：脚手架 + 最小 PWA 壳 + music-theory 基础库 + 节拍器 + 录音 + onset/BPM 提取 + 节奏评分 + 模板评语 + IndexedDB 存档。
- **M2 音准训练**：音高提取(cents) + 乐器分类练习 + 音准评分维度 + 四维聚合 + 训练计划。
- **M3 PWA 完整化 + Capacitor 安卓包**：离线资源齐全（aubio 内置入缓存）、真机录音授权实测、构建 APK 直装、iOS 添加到主屏幕验证。
- **M4 可选云评语开关**：模式 B GLM-4-Flash 境内云函数代理 + 设置页开关（默认关）+ 合规说明。

## 4. 各里程碑任务清单

### M1（依赖：无）
- **T1** 脚手架与 PWA 壳｜skill: web-pwa｜验收：`npm run dev` 可加载、manifest 可安装、SW 注册并 `activated`｜依赖：无
- **T0** music-theory 基础库｜skill: music-theory｜验收：`tests/theory.test.js` 全绿——频率↔音名(A4=440)互转、MIDI↔音高互转、音程/音阶/和弦计算、拍号(4/4,3/4,6/8)解析均确定正确｜依赖：无
- **T2** 节拍器｜skill: rhythm-training｜验收：可调 BPM 与拍号（拍号来自 `src/theory/`），声音/视觉同步误差 <50ms｜依赖：T1, T0
- **T3** 录音管线｜skill: recording-upload｜验收：`getUserMedia` 授权后 MediaRecorder 录 m4a/opus/webm，解码为 WAV/PCM，存入 IndexedDB｜依赖：T1
- **T4** 特征提取｜skill: audio-analysis｜验收：`src/analysis/vendor/aubio.wasm` 本地内置且 SW 预缓存（无 CDN）；对 `data/sample.wav` 输出 onset 时间（与标注误差 ≤±25ms）与 BPM（误差 ≤±2）｜依赖：T3
- **T5** 节奏评分 + 模板评语｜skill: scoring-evaluation｜验收：输出节奏维度 0-100（与节拍网格 RMS 误差 ≤40ms 得满分区间，每超 10ms 线性扣分，公式见 `data/weights.json`），模板评语具体到小节，纯本地无网络请求｜依赖：T2, T4
- **T6** IndexedDB 存档｜skill: web-pwa｜验收：一次训练会话持久化，刷新后可回看历史｜依赖：T3, T5

### M2（依赖：T4, T5）
- **T7** 音高提取与音准评分｜skill: audio-analysis + scoring-evaluation｜验收：cents 偏差映射 0-100（|cents|≤5 满分，每超 1 cent 扣 4 分，阈值见 `data/weights.json`）；与参考音误差在量纲内｜依赖：T4, T5
- **T8** 乐器分类与专项练习｜skill: instrument-training｜验收：选乐器后呈现对应练习模板，调用四维评分；音名/调性展示依赖 theory｜依赖：T0
- **T9** 四维聚合｜skill: scoring-evaluation｜验收：音准/节奏/速度/完整性 加权得总分，JSON schema 稳定可序列化（速度稳定性来自 BPM 方差、完整性来自 onset 覆盖率）｜依赖：T7, T8, T0
- **T10** 练习任务模板 + 训练计划｜skill: instrument-training｜验收：基于 T9 分数生成可执行、带时间段的训练计划｜依赖：T9

### M3（依赖：T6, T10, T4）
- 依赖 T10 已由 v1 buildPlan 覆盖，经批准可先行（2026-08-29 用户拍板）。
- **T11** 离线资源完备｜skill: web-pwa｜验收：断网后核心训练+回看可用；`sw.js` 缓存清单含 `aubio.wasm` 与 `data/`，`tests/offline.test.js` 通过｜依赖：T6, T10, T4
- **T12** Capacitor 安卓包｜skill: web-pwa｜验收：构建 APK，真机首次录音授权可用、安装即用；**不含** chinese-network-backend 标签（仅权限/打包配置）｜依赖：T11
- **T13** iOS PWA 验证｜skill: web-pwa｜验收：Safari 添加到主屏幕后全屏运行、录音可用｜依赖：T11

### M4（依赖：T9，可选）
- **T14** GLM-4 代理｜skill: chinese-network-backend + scoring-evaluation｜验收：云函数托管于微信/阿里/腾讯云（**非** Supabase/Google/Firebase），收特征 JSON 返自然评语，超时/失败回退本地模板｜依赖：T9
- **T15** 设置开关｜skill: scoring-evaluation + web-pwa｜验收：模式 B 默认关，开启走云函数，关闭后零云流量（网络面板无外联）｜依赖：T14

## 5. 技术约束重申

- **境内可用 / 云边界**：默认零云依赖；禁用 Supabase/Google/Firebase。**允许清单**——模型供应商：智谱 GLM-4（境内合规）；云函数托管：微信云开发 / 阿里云 / 腾讯云。GLM-4 仅作为模式 B 的模型，其运行必须落在上述境内托管上，否则不可启用。
- **零云依赖评分**：四维评分完全来自确定性数学——音准 cents 偏差、节奏 ms 误差、速度稳定性（BPM 方差）、完整性，非大模型。
- **「确定性」口径收紧**：评分层（cents/ms→分数）为确定性、可复现；特征提取层（aubio 信号处理）属近似计算，跨平台/采样率可能略有差异，验收以容差阈值（见 T4/T5/T7）为准，不要求比特级一致。
- **分析引擎**：Web Audio API + **本地内置** aubio.js WASM 端侧提取特征；WASM 文件随仓库内置并经 SW 离线缓存，禁止运行时从 CDN 拉取（保证离线 PWA 与零云依赖）。
- **双模式**：A 默认免费离线 + 规则模板评语；B 可选 GLM-4 云评语（默认关，托管于境内云）。
- **录音**：getUserMedia 授权；MediaRecorder 输出 m4a/opus/webm；分析前解码为 WAV/PCM。
- **四维量纲**：音准/节奏/速度/完整性，各 0-100，带权重与量纲；评价具体到小节/时间段；改进计划可执行。阈值集中维护于 `data/weights.json`。
- **分发**：Web/PWA 免上架；安卓 Capacitor APK 直装；iOS 用 PWA 添加到主屏幕。
- **标准库优先**：优先浏览器原生 API，不引重型第三方；aubio.js 以 WASM 形式本地内置。

## 6. 风险与待确认项

- **真机录音授权**（M3 关键）：iOS Safari `getUserMedia` 仅 https + 用户手势触发，需真机实测。
- **aubio WASM 离线来源**：已锁 T4 本地内置、T11 SW 缓存；待确认 WASM 体积对低端安卓 SW 缓存影响。
- **m4a/opus 解码为 WAV/PCM** 的浏览器兼容性（Safari 编解码差异）。
- **模式 B 合规**：启用需 ICP 备案/HTTPS 与内容合规，默认关闭规避；GLM-4 供应商资质需产品确认。
- **拍号/节奏记谱复杂度**（复合拍、附点）对节奏评分量纲影响，最小可用集待确认。
- **Capacitor APK** 录音权限声明与直装分发合规边界待法务确认。
- **曲库与乐器分类范围**（先支持哪几类）待产品确认；theory 库已先行（T0）避免 M1 空洞。
