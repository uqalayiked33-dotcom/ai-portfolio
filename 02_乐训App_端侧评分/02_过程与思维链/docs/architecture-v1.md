# 乐训 LeTrain · v1 完整体验 增量架构设计

> 文档角色：架构师（高见远）增量设计 + 任务分解
> 适用范围：在 M1 节奏训练 MVP 之上，打磨出真正可用的 v1 原型（5 项功能）
> 权威源：`docs/设计要求.md`（v0.2）+ `PLAN.md`；冲突以设计要求.md 为准
> 硬规则（来自 AGENTS.md）：中文注释；评分确定性数学（禁大模型算分）；禁运行时外联 CDN/云；改动后须 `node tests/run.js` 与 `node tests/scoring.test.js` 通过；新增 `.js` 须 `node --check` 通过；产物全部落在 `~/Desktop/乐训`

---

## 0. 现有代码现状（已实际读取）

| 文件 | 现状与对 v1 的影响 |
| --- | --- |
| `src/theory/theory.js` | 纯函数库，无副作用。v1 直接用，无需改动。 |
| `src/rhythm/metronome.js` | Web Audio 前瞻调度节拍器，v1 直接复用。 |
| `src/recording/recorder.js` | 录音→`extractPCM`→WAV。提供 `encodeWav` 便于回放；v1 复用，无需改解码。 |
| `src/analysis/features.js` | 纯 JS 兜底 onset/BPM（签名 `extractFeatures(pcm,{sampleRate})→{onsets,bpm,envelope}`），`AUBIO_READY=false`。**需新增 per-onset 响度（RMS）与乐器检测参数注入**。 |
| `src/scoring/rhythm.js` | `scoreRhythm(input)→{dimensions:{rhythm,speed,completeness,pitch:null},total,comment,plan}`；权重 `DEFAULT_WEIGHTS`（节奏.3/速度.2/完整性.2 + pitch 占位 .3）；`SCHEMA_VERSION=1`。**需新增 dynamics 维度、errors 结构、按乐器类型的权重**。 |
| `src/pwa/db.js` | IndexedDB 存档；`putSession` 存 `exercise/score/audioBlob/meta`。**需把乐器信息写入 meta，errors 随 score 已可存**。 |
| `src/main.js` | 闭环编排。需接入乐器选择、新评分、雷达图与时间轴渲染。 |
| `index.html` | 已有 metronome/record/output/history 四段。需加乐器下拉、雷达容器、时间轴容器、移动端样式。 |
| `data/weights.json` | 当前为 M1 占位（pitch .3 + 节奏.3/速度.2/完整性.2）。**需重构为按乐器类型（percussion/pitched）的权重表**。 |
| `tests/*.js` | `run.js` 入口跑 `theory.test.js`+`scoring.test.js`，纯 `node:assert`。`scoring.test.js` 断言 `dimensions.pitch===null` 且 rhythm/speed/completeness 为有限数 → **v1 必须保留 `pitch:null` 字段、保留这三个维度键名**，否则测试会挂。 |

---

## 1. 实现方案与框架选型

- **维持原生 ES module + 纯 JS**，不引入任何框架（与 M1 一致）。无第三方运行时依赖。
- 雷达图：**纯 SVG**（矢量、易响应式、可访问、零依赖）；禁止引入 d3/echarts 等重型库。Canvas 仅作备选（见待明确项）。
- 特征提取：**维持纯 JS 兜底**（aubio WASM 仍在 M3 引入），保持 `extractFeatures` 签名稳定，仅内部扩展返回值与可选 `onsetParams`。
- 评分：**确定性数学**，无随机、可复现（与现有 `scoring.test.js` 的"多次运行结果可复现"断言一致）。
- 存储：IndexedDB 原生 Blob 存储（录音实体），分值 JSON 内联 errors/雷达数据。

---

## 2. 文件列表（相对 `~/Desktop/乐训`）

| 路径 | 类型 | 职责 |
| --- | --- | --- |
| `src/instrument/instrument.js` | **新增** | 打击乐预设定义与查询。导出 `INSTRUMENT_PRESETS`、`getInstrument(id)`、`getOnsetParams(id)`、`INSTRUMENT_TYPE='percussion'`、`PERCUSSION_DIMENSIONS`。每个预设含：`onsetParams`（灵敏度/军镲模式）、`dimensions`（启用维度）、可选 `expectedDynamics`。 |
| `data/instruments.json` | **新增** | 乐器预设的**单一配置源**（与 `INSTRUMENT_PRESETS` 镜像，便于非开发调整）。浏览器端 `instrument.js` 优先 `fetch` 此文件、失败回退到内嵌默认值（保证 Node/tests 与离线可用）。 |
| `src/analysis/features.js` | **修改** | `extractFeatures` 增加 `opts.onsetParams`（cymbalMode 高频预加重、阈值倍率、最小间隔），返回值新增 `onsetLoudness:number[]`（按本段最大 onset RMS 归一化到 0–1，长度同 `onsets`）。保持 `AUBIO_READY=false` 与既有返回字段。 |
| `src/scoring/rhythm.js` | **修改** | 新增 `dynamicsScore(onsetLoudness, expected?)`；新增 `buildErrors({grid,onsets,onsetLoudness,...})` 输出结构化错误清单；`scoreRhythm` 维度增加 `dynamics`，`pitch` 对打击乐保持 `null`；聚合按 `weights`；`SCHEMA_VERSION` 1→2；`comment`/`plan` 纳入力度与错误清单；`loadWeights(path, type)` 支持按乐器类型读取权重。 |
| `src/scoring/errors.js` | **新增** | 错误清单构造函数（也可内联于 rhythm.js；独立文件便于单测）。见 §3.3。 |
| `src/ui/radar.js` | **新增** | `drawRadar(container, dimensions, {labels,max=100})`：纯 SVG 4 轴雷达图（打击乐 4 维度），响应式 viewBox。 |
| `src/ui/timeline.js` | **新增** | `renderTimeline(container, {errors,duration,audioBlob})`：时间轴标注每个 onset 偏差，点击定位并播放对应音频片段（基于已存 `audioBlob` 创建 `<audio>` 设 `currentTime`）。 |
| `src/main.js` | **修改** | 接入乐器下拉；将预设 `onsetParams` 传入 `extractFeatures`；调用新 `scoreRhythm`；渲染雷达图 + 时间轴 + 回放；会话 `meta` 写入乐器信息。 |
| `index.html` | **修改** | 增加乐器 `<select>`、雷达图容器 `#radar`、时间轴容器 `#timeline`；移动端样式（大触控区、响应式、底部固定录音按钮、安全区 `env(safe-area-inset-bottom)`）；保持 PWA 形态。 |
| `data/weights.json` | **修改** | 重构为按乐器类型权重表：`percussion`={节奏.40/速度.25/完整性.20/力度.15}；`pitched`={音准.30/节奏.30/速度.20/完整性.20}（为管乐预留）。维度参数集中此处。 |
| `src/pwa/db.js` | **修改** | `putSession` 的 `meta` 增加 `instrumentId`/`instrumentType`；可选为 sessions 库增加 `byInstrument` 索引（v1 可不做）。errors/雷达数据已随 `score` JSON 存。 |
| `tests/features.test.js` | **新增** | 验证 `extractFeatures` 新增 `onsetLoudness` 长度/范围与 `onsetParams` 生效（确定性、可复现）。 |
| `tests/scoring.test.js` | **修改** | 扩展断言：dynamics 维度存在且为有限数、errors 结构字段齐备、权重聚合（40/25/20/15）正确、确定性复现。**保留 `pitch===null` 与 rhythm/speed/completeness 断言不破坏**。 |
| `docs/设计要求.md` | **修改** | 追加 v0.3 变更记录：锁定 v1=打击乐、含力度维度、采用最终权重方案（待评审拍板后补）。 |

> 注：仅做设计，不写实现代码；上述"修改/新增"为任务分解，见 §7。

---

## 3. 数据结构与接口（函数签名）

### 3.1 乐器模块 `src/instrument/instrument.js`

```js
// 预设条目结构
interface InstrumentPreset {
  id: string;            // "bass_drum" | "snare" | "cymbal"
  label: string;         // "大鼓" | "小军鼓" | "军镲"
  type: "percussion";    // v1 仅打击乐
  onsetParams: {
    thresholdMultiplier: number;  // ODF 阈值倍率，越大越迟钝（默认 1.0）
    cymbalMode: boolean;          // 军镲：高频预加重 + 放宽最小间隔
    minIntervalMs: number;        // 最小起音间隔（军镲可更大）
  };
  dimensions: string[];  // ["rhythm","speed","completeness","dynamics"]
  expectedDynamics?: number; // 可选：0–1 目标力度（v1 默认不填，仅评一致性）
}

export const INSTRUMENT_PRESETS: InstrumentPreset[];
export const INSTRUMENT_TYPE = "percussion";
export const PERCUSSION_DIMENSIONS = ["rhythm","speed","completeness","dynamics"];

export function getInstrument(id: string): InstrumentPreset;          // 默认返回 snare
export function getOnsetParams(id: string): InstrumentPreset["onsetParams"];
export function getDimensions(id: string): string[];
```

### 3.2 特征层 `extractFeatures`（修改签名，向后兼容）

```js
// 入参新增可选 onsetParams；返回新增 onsetLoudness
function extractFeatures(pcm, opts?: {
  sampleRate?: number;
  onsetParams?: { thresholdMultiplier?: number; cymbalMode?: boolean; minIntervalMs?: number };
}): {
  onsets: number[];        // 起音时刻（秒，升序）—— 现有
  bpm: number;             // 估计速度 —— 现有
  envelope: number[];      // 帧能量包络 —— 现有（可视化用）
  onsetLoudness: number[]; // 新增：每个 onset 的响度，按本段最大 onset RMS 归一化到 0–1
};
```

- `onsetLoudness[i]` 对应 `onsets[i]`；计算方式：在 onset 时刻**向前 50ms、向后 250ms** 窗口内取单声道 PCM 的 RMS，再除以本段所有 onset RMS 的最大值 → 相对响度 0–1（抗麦克风增益差异）。**窗口向后放宽的原因**：纯 JS 兜底检测器通常把 onset 落在能量上升起点（相对真实击打中心偏早约 0~120ms），对称 ±50ms 会错过击打主体能量；采用 `[-50ms,+250ms]` 可稳健覆盖击打主体。
- `cymbalMode` 开启时：先对 PCM 做一阶高频预加重（`y[n]=x[n]-0.97*x[n-1]`）再算包络，缓解军镲宽谱拖尾导致的漏检/误检。

### 3.3 评分层 `src/scoring/rhythm.js`（修改）

```js
// 力度维度（0–100）
function dynamicsScore(onsetLoudness: number[], expected?: number): number;
//   组分A：段落内一致性 = 100 - k * 归一化标准差（std/均值）
//   组分B（仅当 expected 提供）：与预期力度吻合度 = 100 - |meanLoud - expected|*scale
//   v1 默认只算组分A（expected 留空），组分B 待练习曲库具备力度标记后启用

// 结构化错误清单
function buildErrors(args: {
  grid: number[]; onsets: number[]; onsetLoudness: number[];
  toleranceMs: number; dynamicsRef?: number;
}): ErrorItem[];

interface ErrorItem {
  time: number;            // 时间戳，单位秒（统一！）
  type: "timing" | "miss" | "extra" | "dynamics";
  magnitudeMs: number | null; // timing→偏差毫秒(绝对值)；dynamics→归一化幅度(0–1)或 dB；其余 null
  direction: "early" | "late" | "louder" | "softer" | "none";
}

// 主函数（维度新增 dynamics，pitch 保持 null）
function scoreRhythm(input: {
  onsets: number[];
  onsetLoudness?: number[];   // 新增
  grid?: number[];
  bpm?: number; beatsPerBar?: number; duration?: number; startTime?: number;
  instrumentType?: "percussion" | "pitched";  // 默认 percussion
  weights?: object;
}): {
  dimensions: { rhythm:number; speed:number; completeness:number; dynamics:number; pitch:null };
  total: number;
  comment: string;
  plan: string;
  errors: ErrorItem[];        // 新增
};

export const SCHEMA_VERSION = 2;   // 由 1 升级（见 §6）
```

- **聚合公式（最终采用权重）**：对打击乐，`total = rhythm*0.40 + speed*0.25 + completeness*0.20 + dynamics*0.15`（四权重和=1，直接加权和；代码保留按和归一化以兼容管乐）。
- `pitch` 对打击乐恒为 `null` 且**不计入** total（保证 `scoring.test.js` 现有断言不破）。

### 3.4 `loadWeights`（修改）

```js
async function loadWeights(path?: string, instrumentType: "percussion"|"pitched" = "percussion"): Promise<Weights>;
// 返回对象含 rhythm/tempo/completeness/dynamics 键（打击乐），
// 与现有 tests 使用的 weights.rhythm/weights.tempo/weights.completeness 兼容。
```

### 3.5 存储层 `src/pwa/db.js`（修改）

```js
// putSession(session) 的 meta 建议字段（向后兼容，全可选）
meta: {
  bpm, timeSignature, beatsPerBar, detectedBpm, duration, onsetCount,
  instrumentId: string,        // 新增
  instrumentType: "percussion" // 新增
}
// audioBlob（已存）用于时间轴点击回放；errors/雷达数据已内联在 score 中。
```

---

## 4. 程序调用流程

```
选乐器(下拉) ──getOnsetParams(id)──► onsetParams
        │
        ▼
开始节拍器(Metronome, BPM/拍号)
        │
        ▼
录音(getUserMedia + MediaRecorder) ──stop──► Blob
        │
        ▼
extractPCM(blob) ──► {sampleRate, channelData, duration}
        │
        ▼
extractFeatures(pcm, {sampleRate, onsetParams})
        └─► {onsets, onsetLoudness, bpm, envelope}
        │
        ▼
buildGrid({bpm, beatsPerBar, duration})  （或调用方传入）
        │
        ▼
scoreRhythm({onsets, onsetLoudness, grid, bpm, beatsPerBar, duration,
             instrumentType:"percussion", weights})
        └─► {dimensions{rhythm,speed,completeness,dynamics,pitch:null},
              total, comment, plan, errors[]}
        │
        ├─► drawRadar(#radar, dimensions)          // 纯 SVG 4 轴
        ├─► renderTimeline(#timeline, {errors, duration, audioBlob})  // 点击回放
        └─► putSession({exercise, score, audioBlob, meta:{instrumentId,...}})
                    │
                    ▼
              refreshHistory()  // 含分数摘要，点击可回看（含雷达/时间轴重渲染）
```

回放：时间轴 marker 点击 → 由 `audioBlob` 创建 `<audio>`、设 `currentTime = error.time - 0.3`、播放 `error.time ± 0.5s` 窗口（用 `timeupdate` 到点停）。

---

## 5. 最终采用的权重方案（落到 `data/weights.json`）

**冲突说明**：`PLAN.md` M1 用 节奏.3/速度.2/完整性.2 + pitch 占位 .3（pitch 为 null 不计入，实际三维度等比）；`docs/设计要求.md` §5.1 给出打击乐 **节奏40 / 速度25 / 完整性20 / 力度15**。

**设计决策（建议，需总监拍板）**：v1 已确认包含"力度维度（dynamics）"且 v1=打击乐不评音准，故采用 `设计要求.md §5.1` 的权重作为**最终方案**：

| 类型 | 节奏 | 速度 | 完整性 | 力度 | 音准 |
| --- | --- | --- | --- | --- | --- |
| 打击乐（v1） | 0.40 | 0.25 | 0.20 | 0.15 | —（null，不计） |
| 管乐（预留） | 0.30 | 0.20 | 0.20 | — | 0.30 |

- `data/weights.json` 重构为 `{version:2, instrumentTypes:{percussion:{...}, pitched:{...}}}`；维度阈值（tolerance_ms、penalty_per_ms、tempo.k、dynamics 一致性系数 k 与吻合度 scale）集中此处。
- `pitch` 在打击乐结果中仍为 `null`（兼容测试），其 0.30 权重仅在 `pitched` 类型启用。

---

## 6. 共享知识（跨文件约定）

- **时间戳单位统一为秒**：`onsets`、`grid`、各 `error.time`、`duration` 一律秒；UI 展示时转 ms / `分:秒.毫秒`。
- **errors 字段命名固定**：`{time:number, type:string, magnitudeMs:number|null, direction:string}`。
  - `type` ∈ `timing | miss | extra | dynamics`
  - `direction` ∈ `early | late | louder | softer | none`
  - `magnitudeMs` 语义随 type：`timing`→偏差毫秒(绝对值)；`dynamics`→归一化幅度(0–1)或 dB；其余 `null`。
- **力度归一化基准**：`onsetLoudness` 以"本段最大 onset RMS"归一化到 0–1，消除麦克风增益差异（绝对 dB 标定留待校准流程，见待明确项）。
- **SCHEMA_VERSION**：由 `1` 升 `2`（因新增 dynamics 维度与 errors 结构）。旧存档 `pitch:null` 仍兼容回看，仅标记号不同；建议升级。
- **确定性**：所有评分/特征计算为纯数学、无随机、可复现（与 `scoring.test.js` "多次运行结果可复现" 一致）。
- **零外联**：`index.html` 不新增任何 `<script src=CDN>`；SVG/Canvas 原生绘制；`data/*` 由 SW 离线缓存（沿用现有 `sw.js`）。
- **中文注释**：所有新增/修改 `.js` 注释用中文。

---

## 7. 有序任务列表（含依赖、标注新增/修改）

| 编号 | 任务 | 文件 | 类型 | 依赖 |
| --- | --- | --- | --- | --- |
| T-V1-0 | 补 `docs/设计要求.md` v0.3 变更记录（锁定 v1=打击乐+力度维度+最终权重） | `docs/设计要求.md` | 修改 | 设计评审通过 |
| T-V1-1 | 重构 `data/weights.json`：按乐器类型权重表，打击乐 40/25/20/15，新增 dynamics 参数 | `data/weights.json` | 修改 | 无 |
| T-V1-2 | 新增乐器预设模块与配置 | `src/instrument/instrument.js`, `data/instruments.json` | 新增 | 无 |
| T-V1-3 | `extractFeatures` 支持 `onsetParams` 与 `onsetLoudness` | `src/analysis/features.js` | 修改 | T-V1-2 |
| T-V1-4 | 评分层新增 dynamics 维度、errors 结构、按类型权重、SCHEMA_VERSION→2 | `src/scoring/rhythm.js`（+可选 `src/scoring/errors.js`） | 修改/新增 | T-V1-1, T-V1-3 |
| T-V1-5 | 单测：features 新增字段 + scoring 扩展（dynamics/errors/权重/确定性） | `tests/features.test.js`, `tests/scoring.test.js` | 新增/修改 | T-V1-3, T-V1-4 |
| T-V1-6 | `db.js` meta 写入乐器信息 | `src/pwa/db.js` | 修改 | T-V1-4 |
| T-V1-7 | 纯 SVG 雷达图组件 | `src/ui/radar.js` | 新增 | 无（独立 UI） |
| T-V1-8 | 错误时间轴 + 点击回放组件 | `src/ui/timeline.js` | 新增 | T-V1-4 |
| T-V1-9 | `main.js` 串联：乐器选择→分析→四维评分→雷达/时间轴→存档 | `src/main.js` | 修改 | T-V1-2,3,4,6,7,8 |
| T-V1-10 | `index.html` + CSS：乐器下拉、雷达/时间轴容器、移动端适配、底部录音按钮 | `index.html` | 修改 | T-V1-7,8,9 |
| T-V1-11 | 验收：对所有新增/修改 `.js` 跑 `node --check`；跑 `node tests/run.js` 与 `node tests/scoring.test.js` | — | 验证 | 全部 |

> 依赖包列表：**空**（仅原生 ES module + Web Audio API + IndexedDB + 原生 SVG）。aubio WASM 仍按 `PLAN.md` 于 M3 引入，v1 维持纯 JS 兜底，不引入。

---

## 8. 待明确事项（需总监/产品拍板）

1. **力度权重最终值**：我建议采纳 `设计要求 §5.1` 的 40/25/20/15（力度 15%）。备选：若暂弱化力度则为 50/31/19。→ 因 5 项功能已明确要求力度维度，建议采用 40/25/20/15。
2. **"与预期力度吻合度"是否启用**：v1 建议**仅评"段落内响度一致性"**（组分A），目标吻合度（组分B）依赖练习曲库提供力度标记，留到内容元数据具备后启用。是否同意？
3. **雷达图 SVG 还是 Canvas**：建议 **SVG**（矢量、响应式、零依赖、易做高亮）。Canvas 仅作高密度数据备选，v1 不需要。
4. **SCHEMA_VERSION 1→2 升级**：建议升级（仅标记号变化，旧存档仍兼容回看）。
5. **军镲 `cymbalMode` 检测参数**（高频预加重系数、最小间隔）需真机实测标定，v1 先给经验默认值，后续据真机数据调优。
6. **`onsetLoudness` 归一化基准**：建议"本段最大 onset RMS"归一化（抗增益）；若需绝对 dB 标定，则需增加校准流程（暂不纳入 v1）。
7. **历史 `byInstrument` 索引**：v1 是否需要按乐器筛选历史？默认不做，仅 meta 记录。

---

## 9. 依赖关系与实现顺序总表

| 阶段 | 编号 | 任务 | 依赖 | 新增/修改 |
| --- | --- | --- | --- | --- |
| 0 规范 | T-V1-0 | 设计要求.md 变更记录 | 评审通过 | 修改 |
| 1 配置 | T-V1-1 | weights.json 权重重构 | — | 修改 |
| 1 配置 | T-V1-2 | 乐器预设模块+配置 | — | 新增 |
| 2 特征 | T-V1-3 | features 加 onsetLoudness/参数 | T-V1-2 | 修改 |
| 3 评分 | T-V1-4 | 评分加 dynamics/errors/权重 | T-V1-1,T-V1-3 | 修改/新增 |
| 3 测试 | T-V1-5 | 单测扩展 | T-V1-3,T-V1-4 | 新增/修改 |
| 4 存储 | T-V1-6 | db meta 写乐器 | T-V1-4 | 修改 |
| 5 UI | T-V1-7 | SVG 雷达图 | — | 新增 |
| 5 UI | T-V1-8 | 时间轴+回放 | T-V1-4 | 新增 |
| 6 串联 | T-V1-9 | main.js 串联 | T-V1-2,3,4,6,7,8 | 修改 |
| 6 串联 | T-V1-10 | index.html 移动端 | T-V1-7,8,9 | 修改 |
| 7 验收 | T-V1-11 | node --check + tests/run.js | 全部 | 验证 |

**推荐实现顺序（线性）**：T-V1-0 → T-V1-1 → T-V1-2 → T-V1-3 → T-V1-4 → T-V1-5（含回归现有测试）→ T-V1-6 → T-V1-7 → T-V1-8 → T-V1-9 → T-V1-10 → T-V1-11。

> 说明：T-V1-7（雷达图）独立于评分链，可与 T-V1-3/4 并行；但为降低集成风险，建议按上表顺序串行推进。
