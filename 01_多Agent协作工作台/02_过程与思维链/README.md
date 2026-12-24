# 多 Agent 协作工作台

用多个免费/低价模型分工完成项目：**规划(强) → 实施(免费) → 审核(交叉验证)**，
人是最终关卡。核心机制：**仓库内文件即共享内存** + **opencode 无头调用**。

## 本机现状（2026-08-26 探测）

| Agent | 无头调用 | 角色 | 备注 |
|-------|---------|------|------|
| opencode | ✅ `opencode run -m <模型>` | 主力 worker | 免费池: x-preview-f / hy3 / mimo-2.5 / nemotron-ultra 等 |
| hermes | ✅ `hermes -z "<任务>"`（已接 OpenCode Free） | 审核员/备选 worker | 能读写文件、执行命令；`hermes:<模型>` 可指定模型 |
| dsh | ✅ `node <DSH内置bin.js> --profile headless "<任务>"` | 审核员/备选 worker | DeepSeek Harness；路由写 `dsh` 即可，审核实测19s全场最快 |
| workbuddy | ✅ `workbuddy CLI`(内置codebuddy) | 审核员/备选 worker | 腾讯 CodeBuddy CLI；默认免费 hy3（ox-alpha 已失效），可用 workbuddy:<model> 自选模型 |

> 路由语法（positions.json / 任务 stage 的 backend 字段，前缀路由）：
> - `opencode/<model>` 走 opencode；`hermes` / `hermes:<model>` 走 hermes
> - `dsh` / `dsh:<profile>` 走 DSH；`workbuddy` 走 CodeBuddy 默认免费 hy3（ox-alpha 已失效），`workbuddy:<model>` 自选模型
> 审核员默认用 hermes——与 coder 不同工具链，交叉验证更可信；现已有 opencode/hermes/dsh/workbuddy 四个可脚本化 worker 可任意组合。

## 快速开始

```bash
cd workbench

# 0. 扫描本机所有 agent 与模型 → 生成花名册 roster.json
python3 workbench.py roster --rescan

# 1. 给候选模型做同题测试，看谁强谁快（并行，几分钟）
python3 workbench.py bench
python3 workbench.py bench --include-paid   # 附加 deepseek/glm 低价档
python3 bench_hard.py                       # 困难题第二轮（四则运算求值器）

# 2. 人事顾问 HR 根据花名册+实测历史，为岗位推荐人选（--apply 写入 positions.json）
python3 workbench.py hr "要做一个高并发爬虫，需要强规划+稳健实施+严格安全审计"
python3 workbench.py hr "简单脚本批量重命名文件" --apply   # 轻任务，让HR直接落定

# 3. DIY 岗位：直接编辑 positions.json，把任意岗位(id)映射到任意 agent/模型
#    格式见文件内注释；新增岗位只需在 tasks/*.json 里引用该 id

# 4. 生成项目计划
python3 workbench.py plan "写一个Markdown转HTML的小工具"

# 5. 跑流水线：编码 → 审查 → 驳回自动返工(max_retries次) → 客观验证
python3 workbench.py run tasks/demo.json

# 6. 生成可视化看板（节点架构图 + 花名册 + 会话时间线），--open 直接用浏览器打开
python3 workbench.py status --open
```

## 组织架构：花名册 + DIY 岗位 + HR 顾问

像公司有员工和岗位，工作台把"谁"和"做什么"解耦：

- **花名册 roster.json**（自动扫描）：本机所有 agent（CLI 可脚本化 / 桌面应用）及其内置模型。新装 agent 后跑一次 `--rescan` 即入册。
- **岗位 positions.json**（你 DIY）：`{id, name, icon, desc, prompt, backend}`，backend 指向花名册里的 `agent` 或 `agent/model`。默认含 planner / coder / reviewer / hr 四岗。
- **HR 顾问 hr 命令**：调 HR 模型，喂入花名册+bench 实测历史，输出 JSON 岗位分配建议；`--apply` 一键落定。决策原则：数据优先、多样性制衡、成本敏感、留有余量。
- **任务 tasks/*.json**：`stages[].role` 引用岗位 id，运行时自动注入该岗位的 prompt 与 backend——换人换模型只改 positions.json，不动任务文件。

## 工作流可视化

`workbench.py status` 生成自包含的 `state/dashboard.html`（零依赖，浏览器直接打开）：

- **节点架构图**：需求→规划→实施→审核→交付 的竖向数据流，驳回返工的橙色回退流，HR 的蓝色建议流；点击任意节点看岗位详情（在岗模型、近期会话）
- **花名册表**：本机全部 agent、类型、接入方式、模型清单
- **会话时间线**：每次 agent 会话的角色/模型/耗时/VERDICT 判定，按运行分组

概念流程：

```mermaid
flowchart LR
    R[需求+PLAN.md] --> P[planner 规划<br>强模型·低频]
    P --> C[coder 实施<br>免费模型·高频]
    C --> V{reviewer 审核<br>跨工具交叉验证}
    V -- REJECT -->|"反馈返工 ≤max_retries"| C
    V -- PASS --> O[客观verify_cmd<br>+ 人工终审]
    HR[HR顾问] -.建议岗位人选.-> P
    HR -.-> C
    HR -.-> V
```

## 目录结构

```
workbench/
├── workbench.py       编排器（bench/plan/run）
├── routing.json       角色→模型路由（可选，覆盖内置默认）
├── roles/             planner.md / coder.md / reviewer.md 角色 prompt
├── tasks/             流水线定义 JSON
├── context/           共享上下文: PLAN.md 计划, DECISIONS.md 决策记录
├── state/             每次 agent 会话的完整存档（审计用）
└── demo-output/       demo 工作目录
```

## 工作原理

1. **共享上下文**：每个 agent 启动时自动注入 AGENTS.md（通用规则）+ PLAN.md（当前计划）+ 角色模板，产出落盘到文件——agent 之间通过文件通信，无需消息总线
2. **成本路由**：规划/审核是低频高价值 → 用强模型；实施是高频大头 → 免费额度
3. **质量闭环**：reviewer 必须实际运行代码才能给 PASS/REJECT；REJECT 自动带反馈返工；最后还有本地命令客观验证（不信任任何 LLM 的自我汇报）

## 安全模型

- **verify_cmd 属用户自有信任级别**：客观验证命令只来自仓库内本地任务文件（`tasks/*.json`），由使用者亲手编写，与你自己在终端敲命令同级可信，故以 shell 形式执行。工作台从不从模型输出中提取或接受任何待执行命令。
- **模型输出永不直接 exec()**：评分脚本（grade_bench.py / bench_hard.py）把模型代码写入临时文件，由独立 Python 子进程隔离运行（stdin 关闭、timeout=10s），仅解析其 stdout 中的结果标记；模型代码崩溃、超时或含恶意内容均不影响主进程。
- **工作目录锁定**：任务的 `workdir` 经 resolve 后必须位于工作台根目录内，越界（如 `../../tmp/evil`）直接拒绝执行，防路径遍历。
- **任务结构前置校验**：缺 `stages` / `role` / `instruction` 或角色名非法时，给出中文错误提示后退出，不进入流水线、不拉起任何 worker。
- **计划原子写入**：context/PLAN.md 通过临时文件 + `os.replace` 原子替换，中断不会留下半截内容。

## 升级路线

- **任务多了** → 上 [Vibe Kanban](https://github.com/BloopAI/vibe-kanban)：`npx vibe-kanban`，看板 UI + git worktree 并行隔离，原生支持 opencode
- **hermes 配好 key 后** → 它的 `hermes kanban swarm` 自带"并行worker→verifier→synthesizer"图，可作为第二套编排引擎对比
- **要跨机协作** → hermes peer / MCP server 做共享记忆层

## 成本守则

- 免费模型跑一切常规任务，付费模型只在 bench 证明值得时才上
- 任务粒度小 = 单次会话 token 少 = 免费额度撑得久
- state/ 存档定期清理，避免磁盘堆积
