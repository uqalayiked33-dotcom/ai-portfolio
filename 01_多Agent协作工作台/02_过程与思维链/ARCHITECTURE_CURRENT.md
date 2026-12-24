# ARCHITECTURE_CURRENT —— Agent Team OS 架构现状

> 生成于 Phase 6 收口后（2026-08-28）。本文档描述**当前真实落地的架构**，
> 不是规划图。规划与实际的差异见文末。

## 1. 总体结构

```
协作平台/workbench/                ← 工作台（sync 锚点，独立 git）
├── workbench.py      主入口 + 流水线编排（14 个子命令）
├── event.py          Phase 1  Event Schema（8 事件类型）
├── models.py         Phase 2  Model Registry + Health Monitor
├── router.py         Phase 3  Dynamic Router（确定性评分）
├── taskcard.py       Phase 4  Task Card + Trust Mode
├── orchestrator.py   Phase 5  Orchestrator（对用户显示 HR Agent）
├── bus.py            Phase 6  Event Bus（文件聚合 + 订阅）
├── positions.json    岗位 → 后端分配（唯一 source）
├── roster.json       本机 agent/模型花名册（roster 命令生成）
├── config.json       运行时配置（trust_mode 全局值）
├── roles/            岗位 prompt
├── context/          PLAN.md / DECISIONS.md
├── tasks/            Task Card + task spec（t-*.json）
├── state/            dashboard.html / transcripts / model_health.json（gitignore）
├── channels/         <project>.jsonl 事件通道（gitignore）
└── comms/EXCHANGE.md 同步交换文件（agent 写入，DSH 读）
```

## 2. 数据流

```
                 ┌────────────────────────────────────────┐
                 │            交互入口（CLI）              │
                 │  task create / run / orchestrate / ...  │
                 └───────────────────┬────────────────────┘
                                     │
              ┌──────────────────────┼──────────────────────┐
              ▼                      ▼                      ▼
       Task Card 创建          cmd_run 流水线          Orchestrator 调度
       (taskcard.py)          (workbench.py)          (orchestrator.py)
              │                      │                      │
              │              route(每 stage)                  │
              │              (router.py 评分)                 │
              │                      │                      │
              │              run_stage → worker              │
              │              (4 后端路由)                    │
              │                      │                      │
              └──────────┬───────────┴──────────┬───────────┘
                         ▼                      ▼
                event.emit(...)         models.record_*()
                         │                      │
                         ▼                      ▼
         channels/<project>.jsonl   state/model_health.json
         （append-only，机器源）     （健康度，router 评分输入）
                         │
                         ▼
                  bus.py 聚合读取
          （tail / stats / EventBus.subscribe）
                         │
                         ▼
              dashboard.html（人看板）
              + comms/EXCHANGE.md（DSH 同步）
```

## 3. 核心机制

### 3.1 Event（Phase 1，机器真实状态源）
- 8 类型：task_created/assigned/started/progress_update/blocked/approval_required/completed/failed
- `<workdir>/channels/<project_id>.jsonl` append-only；workdir 在工作台外时镜像到 `协作平台/workbench/channels/`
- state/*.md 保留为人类可读镜像（save_transcript 双写并存）
- 查询：`workbench.py event <project> [--type/--since/--limit/--watch]`

### 3.2 Health（Phase 2，被动优先）
- 四态：HEALTHY / RATE_LIMITED / UNAVAILABLE / DEPRECATED
- 被动记录（最高权重）：run_stage 的 finally 钩子，rc==0 → record_success，否则 record_failure
- 主动探测：`health check`（用户显式）；provider 同步：`health sync`
- 失败模式 6 种：backend_missing（→UNAVAILABLE）/ rate_limited / quota / timeout / provider_error / auth
- 状态转移：err_rate>0.3→RATE_LIMITED；连续 3 败→UNAVAILABLE；探测成功→HEALTHY（1h cooldown）

### 3.3 Router（Phase 3，确定性）
- `score = 0.35·capability + 0.25·health + 0.15·history − 0.15·cost − 0.10·latency`
- 同输入同输出（无随机），router.json 可覆盖权重
- 候选过滤：仅 HEALTHY 且不在 cooldown
- 失败自动重路由：stage 失败 → route() 换模型重试一次
- `--no-route` 走 positions.json 静态默认

### 3.4 Task Card + Trust（Phase 4）
- 卡 ID `t-YYYYMMDD-NNN`，`tasks/<id>.json`
- 每次 cmd_run 自动建卡；状态 pending→running→done/failed 闭环
- Trust Mode 三档（config.json 全局 + 卡级覆盖）：
  - safe：只读，其余全需批准
  - developer（默认）：读+shell+网络放行，允许根内写放行，越根写/删除需批准
  - autonomous：全放行，仅 delete/shell 需批准
- 允许根 = 工作台根 + `WORKBENCH_ALLOW_ROOTS` 环境变量

### 3.5 Orchestrator / HR Agent（Phase 5，按需）
- **非守护进程**：只有显式 `orchestrate` 才跑
- 队列：pending 卡按 (priority, created_at) 排序
- 依赖检查：dependencies 未全 done 不派发
- 卡转译：card_to_task_spec → cmd_run 兼容 spec
- 审批：pending_approvals() 扫 requires_action 事件，**人工决定不自动批准**

### 3.6 Event Bus（Phase 6，文件即总线）
- 无中间件：channels/*.jsonl 的 append-only 天然支持多读者
- `bus tail [project] [--type/--task-id/--since/--watch]`：跨项目聚合流
- `bus stats`：按 event_type/项目/角色三维统计
- EventBus 类：进程内 subscribe + poll_once 增量（offset 记忆）

## 4. 同步与集成

- **EXCHANGE 通道**：`<workdir>/comms/EXCHANGE.md`（agent 写）+ 镜像到工作台 `comms/EXCHANGE.md`；DSH workbench 预设读工作台副本 —— 工作台是 sync 锚点，新项目零重配
- **DSH 预设**：`~/.dsh/.agent-presets/workbench/`（session 级，不绑工作区）
- **跨目录访问**：`WORKBENCH_ALLOW_ROOTS=~/Desktop/乐训`（~/.zshrc）

## 5. 14 个 CLI 命令

| 命令 | Phase | 用途 |
|---|---|---|
| roster / hr / bench / plan | 既有 | 花名册 / 人事推荐 / 同题实测 / 计划生成 |
| run | 既有+3/4 | 流水线（动态路由 + 自动建卡 + 事件）|
| status | 既有+6 | 看板（新增事件流 + 任务卡板块）|
| dsh-log | 既有 | 直读 DSH 落盘会话（兜底）|
| event | 1 | 单项目 channel tail/watch |
| health | 2 | list/check/sync/mark/init |
| route | 3 | 路由决策 explain / --apply 固化 |
| task | 4 | 卡 list/show/create/scan |
| trust | 5 | Trust Mode 查看/设置 |
| orchestrate | 5 | 单卡/队列/循环调度 |
| bus | 6 | 跨项目聚合 tail/stats |

## 6. 规划 vs 实际

| 规划项 | 实际 |
|---|---|
| Phase 2 provider quota API 对接 | 未做（免费 provider 无 API）；留 quota_remaining 字段位 |
| Phase 4 approval 工作流 UI | CLI 列表展示（人工决定），无 UI —— 用户要求不做 UI 优先 |
| Phase 5 常驻 supervisor | 改为按需 orchestrate（用户明确要求非 daemon）|
| Phase 6 消息中间件 | 文件总线（用户要求简单，个人单机）|
| dashboard 全面事件化 | 新增 2 个事件板块，transcript 视角保留并存 |

## 7. 已知限制

1. DSH Web 沙箱内 `Popen("python3")` 解析到 3.9.6 —— 已通过 `from __future__ import annotations` 兼容；本机终端 3.13 无影响
2. latency_p50 为滚动平均近似（非真实百分位）
3. health 表为本地运行时数据（gitignore），跨机需重跑 `health init`
4. 沙箱内无 opencode/hermes CLI，端到端 worker 调用需本机终端验证
