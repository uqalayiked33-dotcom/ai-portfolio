# 工作台通用规则（所有 agent 必读）

## 一、两项目模型（协作平台 × 乐训，独立平级、逻辑联动）
- **协作平台（本仓库）**：多 agent 协作工作台引擎；目标是低成本调度不同 agent + 模型分工。仍不成熟，借「乐训」项目实战反哺完善。路径：`~/Desktop/协作平台/workbench`。
- **乐训（独立平级项目）**：`~/Desktop/乐训`（乐器 / 节奏训练 Web/PWA，自带独立 .git）。与协作平台**平级、互不包含**，防仓库污染；是本平台的第一个实战项目，双向促进。
- **联动方式**：两项目物理分离，仅通过本仓库的 `context/STATUS.md` 共享黑板做逻辑对齐（进度 / 决策 / 阻塞单一事实源）；工作台经 `WORKBENCH_ALLOW_ROOTS=~/Desktop/乐训` 跨目录操作乐训。不要把乐训文件提交进本仓库。

## 二、DSH 协作平台预设（workbench preset）
DSH 桌面 app 启动新会话时，**会话级** 选 Agent 预设。本仓库的协作预设是：
- 预设 ID：`workbench`
- 安装位置：`~/.dsh/.agent-presets/workbench/agent.cordis.yml`
- 名称：「多 agent 协作工作台开发助手」
- 工具栈：文件读写/检索/Shell/Skill/计划模式/AGENTS.md 加载（与 yuexun 同栈，persona 改为协作平台身份）

任何走协作平台流水线的新项目工作区，**新建 DSH 会话时挑 workbench 预设** 即可复用整套同步机制，无需为每个项目再装一个 preset。

## 三、跨 agent 同步通道（comm/EXCHANGE 双写）
- **本项目（协作平台）的交换日志**：`comms/EXCHANGE.md`（仅本地、gitignore）——本仓库内所有 agent（opencode / workbuddy / dsh / hermes）的「用户指令 ↔ 回复」都追加到这里；各 agent 开工前读最新段互相对齐。
- **各项目方交换日志**：项目方（乐训等）自己的 `<项目>/comms/EXCHANGE.md` 由 workbench.py 在 `cmd_run` 每个 stage 收尾自动写（按项目隔离）。
- **workbench.py 自动镜像**：当 `workdir` 不在工作台根时，`log_exchange()` 会同步镜像一条带 `(mirror from workdir=…)` 标记的记录到本仓库 comms/EXCHANGE.md，确保 DSH 在协作平台工作区或任何 CLI 入口跑流水线都能被本仓库 comms 抓取到。
- **流水线总览**：`cmd_run` 整条流水线结束（PASS 或 DONE_NO_REVIEW）时，`_write_platform_summary()` 写一条 `agent=workbench stage=pipeline` 的总览到本仓库 comms/EXCHANGE.md。
- **兜底**：`python workbench.py dsh-log [工作区]` 直读 DSH 落盘会话（zstd 多帧，Node 内置解压）；适用于 DSH 会话已落盘但 EXCHANGE 未及写入的场景。

## 四、路由器策略（手动决策 / 策略 3）
本平台**不**主动拦截其他 agent；入口策略是「手动决策」：
- 你（用户）显式说「用工作台 / 跑流水线 / run workbench」时，作为入口主动调用 `python3 workbench.py run tasks/<name>.json`。
- 其他 agent 也能拉起（hermes `-z`、opencode `run`、workbuddy CLI），不依赖 DSH 在场。
- A2A（agent 互唤）未建，列在平台下一步特性里。

## 五、通用规则
- 使用中文回复
- 只做当前指令范围内的事，最小化改动，不顺手重构
- 不安装任何依赖；标准库优先
- 不修改 roles/、tasks/、workbench.py 及本文件——除非任务指令明确授权（如工作台自身的优化项目）
- 改动完成后：列出你创建/修改的文件清单和验证方式
- 做出的关键决策追加一行到 context/DECISIONS.md 与 context/STATUS.md
