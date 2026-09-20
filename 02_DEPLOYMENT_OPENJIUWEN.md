# NOVA ResearchOS：部署、运行与 openJiuwen 接入手册

> 面向对象：只学过 C 语言和基础机器学习、第一次部署 Agent 系统的大学生。  
> 目标：从“一个空项目目录”走到“本地可运行、多 Agent 可协作、能演进、能在 openJiuwen 生态中展示”的完整操作流程。  
> 原则：**先离线闭环，再接真实模型；先 SDK，再 Studio；先跑通，再美化。**

---

## 0. 你最后会得到什么

完成后，本机应同时具备：

1. `python main.py doctor`：检查 Python、openJiuwen、模型配置、目录权限；
2. `python main.py demo --task lit`：跑一条离线/在线科研任务；
3. `python main.py serve`：启动 NOVA Web 科研进化舱；
4. `python main.py benchmark --policy baseline`：运行基线；
5. `python main.py evolve --epochs 3`：从训练任务中产生候选策略；
6. `python main.py compare --baseline v0 --candidate vN`：输出优化前后比较；
7. openJiuwen Studio 中可通过 HTTP Tool 调用 NOVA；
8. 可选：把 NOVA 的科研流程封装为 JiuwenSwarm Swarm Skill。

---

# 1. 先理解四个组件之间的关系

```mermaid
flowchart LR
    U[用户/评委] --> W[NOVA Web]
    W --> N[NOVA Backend]
    N --> J[openJiuwen Core]
    J --> M[LLM Provider]
    N --> T[NOVA Tools / Evaluators]
    N --> E[NOVA Evolution]
    S[openJiuwen Studio] -->|HTTP Tool| N
    SW[JiuwenSwarm 可选] -->|Swarm Skill / HTTP| N
```

- **openJiuwen Core**：Agent、模型、工作流、团队通信等底层 SDK；
- **NOVA**：你真正参赛的科研协作和自演进系统；
- **Studio**：低代码可视化入口，可把 NOVA 暴露成工具/应用；
- **JiuwenSwarm**：更完整的蜂群/Skill 自演进应用，属于可选加分集成，不应成为 MVP 唯一入口。

---

# 2. 系统要求

## 2.1 推荐环境

最稳妥：

- Windows 10/11 或 Ubuntu 22.04/24.04；
- Python 3.11；
- Git；
- 8 GB RAM 以上；
- 如果只调用云 API，不要求独立显卡；
- Docker Desktop / Docker Engine 仅在 Studio 或容器部署阶段需要。

openJiuwen 当前公开包要求 Python `>=3.11,<3.14`。即使机器上有 Python 3.13，也建议比赛环境优先使用 3.11，第三方依赖兼容性通常更省事。

## 2.2 检查 Python

Windows PowerShell：

```powershell
py -0p
py -3.11 --version
```

Linux：

```bash
python3.11 --version
which python3.11
```

---

# 3. 创建项目环境

## 3.1 Windows

```powershell
cd D:\YourProject
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

如果 PowerShell 禁止脚本，可只对当前用户调整执行策略，或使用 CMD 激活：

```cmd
.venv\Scripts\activate.bat
```

## 3.2 Linux

```bash
cd ~/nova-researchos
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

---

# 4. 让 Codex 开始实现

把三份 Markdown 放在项目根目录，先输入：

```text
请完整阅读 01_CODEX_IMPLEMENTATION_PROMPT.md。
按 P0→P10 实际实现，不要只输出方案。
从环境检测开始，不要未经我允许自动安装或升级依赖。
如果当前目录已经存在代码，先读取并保留已有正确实现。
每一阶段运行测试并更新 docs/IMPLEMENTATION_STATUS.md。
```

如果中途退出，下一次输入：

```text
请先读取 docs/IMPLEMENTATION_STATUS.md、git status 和最近测试结果。
从第一个未通过的 P 阶段继续，不要重写已经通过的模块。
```

---

# 5. 安装 openJiuwen：不要先猜版本

截至 2026-09-13，公开索引显示 openJiuwen Core 有近期版本，PyPI 页面要求 Python `>=3.11,<3.14`。由于发布线可能并行维护，**先查询，再固定**。

```bash
python -m pip index versions openjiuwen
```

记录输出到：

```text
docs/SDK_COMPATIBILITY.md
```

然后安装你选择的版本，例如：

```bash
python -m pip install "openjiuwen==<你确认的版本>"
```

不要在文档里永久写死一个未来可能失效的“最新版”。

安装后：

```bash
python -c "import openjiuwen, importlib.metadata as m; print(m.version('openjiuwen'))"
```

---

# 6. P0：SDK 探针必须先通过

运行：

```bash
python main.py doctor --sdk
```

如果 Codex 还没写好 `main.py`，先让它完成 P0。

输出建议：

```json
{
  "python": "3.11.x",
  "openjiuwen_version": "...",
  "imports": {
    "BaseAgent": true,
    "AgentCard": true,
    "TeamRuntime": true,
    "CommunicableAgent": true,
    "Runner": true
  },
  "team_roundtrip": "PASS",
  "model_live_call": "NOT_RUN_NO_CREDENTIALS"
}
```

## 6.1 为什么一定要探针

openJiuwen 在 2026 年更新较快，`develop` 分支文档和 PyPI 包可能不同。探针实际打印 `inspect.signature()`，才能避免 Codex凭旧文档写出不存在的构造函数。

---

# 7. 配置模型

复制：

```bash
cp .env.example .env
```

Windows 没有 `cp` 时：

```powershell
Copy-Item .env.example .env
```

示例：

```dotenv
NOVA_LLM_PROVIDER=openai_compatible
NOVA_LLM_API_BASE=https://example.com/v1
NOVA_LLM_API_KEY=replace_me
NOVA_LLM_MODEL=replace_me
NOVA_LLM_SSL_VERIFY=true
```

注意：

- `.env` 必须加入 `.gitignore`；
- 不要把 key 放到截图；
- 不要把 key 写入 `models.example.yaml`；
- 比赛提交包只提交示例配置。

---

# 8. 先跑离线模式

在还没有真实 API Key 时，优先完成：

```bash
python main.py doctor
python main.py demo --task lit --mode fixture
python main.py demo --task experiment --mode fixture
python main.py demo --task idea --mode fixture
pytest -q
```

fixture 模式用于：

- 验证数据库；
- 验证 evaluator；
- 验证前端事件；
- 验证 Evolution Gate；
- 验证 benchmark split；
- 不用于对外宣称真实 LLM 成绩。

---

# 9. 启动真实模型最小测试

先只调用一个 Agent：

```bash
python main.py doctor --model
```

必须记录：

- provider；
- model；
- latency；
- token usage（如果 provider 返回）；
- 成功/失败；
- 不记录 API key。

然后：

```bash
python main.py demo --task lit --mode live --max-cases 1
```

先一题，确认费用与输出，再跑更多。

---

# 10. 验证真实多 Agent 通信

运行：

```bash
python main.py doctor --team
```

预期至少产生：

```text
ResearchDirector -> LiteratureScout
LiteratureScout -> EvidenceAuditor
EvidenceAuditor -> ResearchDirector
```

日志中必须有：

```text
session_id
sender_agent_id
recipient_agent_id
message_type
created_at
```

如果页面显示 5 个 Agent，但后端只有一个 LLM 顺序生成 5 段文本，不算真正多 Agent。

---

# 11. 生成 Benchmark

```bash
python scripts/build_benchmark.py --seed 20260913
```

完成后检查：

```text
data/benchmark/train/
data/benchmark/dev/
data/benchmark/validation/
data/benchmark/test/
data/benchmark/manifest.json
```

执行：

```bash
python -m pytest tests/unit/test_split_isolation.py -q
```

确保：

- case_id 不重复；
- test answer 不被 train loader 读取；
- split hash 固定；
- 生成器版本记录。

---

# 12. 跑三类任务

## 12.1 LitAudit

```bash
python main.py demo --task lit --case demo_lit_001 --mode live
```

输出目录：

```text
runtime/runs/<run_id>/
├─ manifest.json
├─ events.jsonl
├─ messages.jsonl
├─ tool_calls.jsonl
├─ blackboard.json
├─ evidence_graph.json
├─ report.json
├─ report.md
└─ evaluation.json
```

## 12.2 ExpDoctor

```bash
python main.py demo --task experiment --case demo_exp_001 --mode live
```

检查 Agent 是否真实读取 CSV/配置，而不是看文件名猜答案。

## 12.3 IdeaForge

```bash
python main.py demo --task idea --case demo_idea_001 --mode live
```

检查输出中的每个 idea 是否有：

```text
prior gap
hypothesis
falsification criterion
minimal experiment
risk
expected observation
```

---

# 13. 启动 Web 科研进化舱

```bash
python main.py serve --host 127.0.0.1 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

## 13.1 页面自检

必须逐项确认：

- 创建任务后后端数据库出现 task；
- Agent 状态来自 WebSocket event；
- Evidence Galaxy 节点来自 `evidence_graph.json`；
- 点击 claim 能看到 source passage；
- 发生 Auditor challenge 时有真实 event；
- 刷新页面仍能恢复历史 run；
- Evolution Tree 来自 policy version store；
- A/B 页面来自 paired compare 结果。

---

# 14. 第一次演进实验

## 14.1 冻结 baseline

```bash
python main.py benchmark \
  --split train \
  --policy baseline \
  --output runtime/experiments/baseline_train
```

然后 validation baseline：

```bash
python main.py benchmark \
  --split validation \
  --policy baseline \
  --output runtime/experiments/baseline_validation
```

## 14.2 开始演进

```bash
python main.py evolve \
  --train-split train \
  --dev-split dev \
  --validation-split validation \
  --epochs 3
```

应该看到类似：

```text
v0
 ├─ candidate c001 prompt_patch -> DEV PASS -> VALIDATION FAIL
 ├─ candidate c002 tool_policy -> DEV PASS -> VALIDATION PASS -> v1
 └─ candidate c003 team_template -> DEV FAIL
```

**有失败候选反而更可信。**

## 14.3 冻结最终策略

```bash
python main.py policy freeze --version v1
```

冻结后 test 阶段不得继续学习。

---

# 15. 正式 Baseline vs Evolved

```bash
python main.py benchmark --split test --policy v0 --repeat 3
python main.py benchmark --split test --policy v1 --repeat 3
python main.py compare --baseline v0 --candidate v1 --split test
```

输出：

```text
runtime/experiments/final_compare/
├─ paired_cases.csv
├─ summary.json
├─ win_tie_loss.json
├─ score_by_task.svg
├─ error_profile.svg
├─ cost_latency.svg
└─ report.md
```

比赛 PPT/页面只从这里读取正式结果。

---

# 16. 开源项目借鉴与合规

## 16.1 Auto Paper

公开介绍可以作为功能/交互灵感，但公开帖子附件若没有清晰开源许可，默认**不要复制其代码**。你可以独立实现：

- 多 Agent 虚拟科研团队；
- 文献调研；
- 知识图谱式视觉；
- 创新点讨论；
- 实验规划；
- 报告生成。

这些都是一般产品思想，不应复制其具体 HTML/CSS/JS 实现或文案。

## 16.2 openJiuwen Core / DeepSearch / JiuwenSwarm

公开仓库采用 Apache-2.0 时，可合法复用，但：

- 保留 LICENSE；
- 复制代码片段时记录来源文件与 commit；
- `THIRD_PARTY_NOTICES.md` 写清楚；
- 不把官方模块声称为团队原创。

## 16.3 AI Scientist

默认只学习“idea → experiment → write → review”的流程。它使用专门源码许可并要求相关披露；如果未来真的复制代码，必须先阅读其 LICENSE，而不是按 MIT/Apache 猜测。

---

# 17. openJiuwen Studio 部署

> Studio 更新快，菜单名称可能变化。下面给出稳定的“契约思想”，实际按钮以当前版本为准。

## 17.1 为什么 Studio 不是第一步

如果你的 NOVA 后端本身都没跑通，就先折腾 Studio，只会把问题混在一起。正确顺序：

```text
NOVA CLI
  ↓
NOVA API
  ↓
Studio 连接 NOVA Tool
```

## 17.2 获取 Studio

优先使用 openJiuwen 官方当前 release/deployment 文档。部署前记录：

```text
Studio release/tag
Git commit
Docker image digest
CPU architecture
Docker version
```

不要把 `latest` 作为最终比赛复现版本。

## 17.3 启动 Studio

如果当前 release 包使用 Compose/deploy script：

```bash
# 示例结构，实际以 release README 为准
cp .env.template .env
bash deploy.sh all
bash deploy.sh status
```

如果使用源码构建，则严格按对应 commit README，不把两套部署流程混在一起。

## 17.4 网络连通

### Studio 和 NOVA 都在本机 Docker 外

NOVA：

```bash
python main.py serve --host 0.0.0.0 --port 8000
```

工具 URL：

```text
http://host.docker.internal:8000/api/studio/...
```

Linux Docker 若没有 `host.docker.internal`，可使用 host-gateway 或同一 compose network。

### 两者都在 Compose

用服务名：

```text
http://nova:8000/api/studio/...
```

不要在容器里写 `127.0.0.1:8000` 期待访问宿主机。

---

# 18. 在 Studio 中创建 NOVA Tools

至少暴露 4 个工具。

## 18.1 Submit Research Task

```http
POST /api/studio/research-task
Content-Type: application/json
```

输入 schema：

```json
{
  "query": "string",
  "task_kind": "auto|lit_audit|exp_doctor|idea_forge",
  "material_refs": ["string"],
  "budget": "low|medium|high"
}
```

返回：

```json
{
  "task_id": "...",
  "run_id": "...",
  "status": "queued"
}
```

## 18.2 Get Run Status

```http
GET /api/studio/runs/{run_id}
```

## 18.3 Get Research Report

```http
GET /api/studio/runs/{run_id}/report
```

## 18.4 Get Evolution Summary

```http
GET /api/studio/evolution/summary
```

返回：当前 baseline、production policy、最近候选、promoted/rejected、主要指标。

---

# 19. 在 Studio 里做一个“科研指挥官 Agent”

Studio Agent 的角色非常薄，只负责：

1. 接收用户自然语言；
2. 判断是创建任务还是查询状态；
3. 调用 NOVA Tool；
4. 把 NOVA 报告展示给用户。

不要在 Studio 再重写一套科研逻辑。核心系统仍在 NOVA。

System prompt 示例：

```text
你是 NOVA ResearchOS 的前台科研指挥官。
你不直接伪造科研结论，而是通过 NOVA 工具发起科研任务。
当任务较复杂时，提交后返回 run_id；查询运行状态，完成后读取结构化报告。
任何引用、实验结果和演进结论必须来自工具返回。
```

---

# 20. JiuwenSwarm 可选加分集成

JiuwenSwarm 官方公开能力包括：

- Agent Team / Leader-Teammate；
- Swarmflow；
- Skills；
- Skill Self-Evolution；
- Auto Harness。

## 20.1 安装前先看官方版本

```bash
python -m pip index versions jiuwenswarm
```

再按当前官方 README 安装/初始化，不要照搬旧版本命令。

## 20.2 把 NOVA Research Skill 变成 Swarm Skill

建议创建：

```text
swarm_skills/nova-research-audit/
├─ SKILL.md
├─ roles/
│  ├─ scout.md
│  ├─ auditor.md
│  └─ synthesizer.md
├─ workflow.md / bind.md   # 以当前规范为准
└─ scripts/
   └─ workflow.py
```

最重要的是：

- Skill 里调用 NOVA HTTP API；
- 不复制一整套 NOVA backend；
- Skill 演进经验可回传 NOVA `Evolution Memory`；
- NOVA 的 validation gate 决定是否正式升级生产策略。

## 20.3 演示“双层演进”

可以展示：

```mermaid
flowchart LR
    A[JiuwenSwarm Skill Experience] --> B[NOVA Failure Miner]
    C[NOVA Benchmark Failure] --> B
    B --> D[Candidate Research Skill]
    D --> E[Validation Gate]
    E -->|PASS| F[Production Skill vN+1]
```

这样“用官方 Skill 自演进”与“你自己设计的可验证科研策略升级”结合，比单纯调用一个官方 `/evolve` 更有说服力。

---

# 21. DeepSearch 可选接入

openJiuwen DeepSearch 可作为在线文献/知识检索 provider。

NOVA 的接口层定义：

```python
class ResearchSearchProvider(Protocol):
    async def search(self, query: str, top_k: int) -> list[SourceChunk]: ...
```

实现：

```text
LocalCorpusProvider   # benchmark 默认
DeepSearchProvider    # live demo
OptionalWebProvider   # 其他合法搜索 API
```

## 为什么 benchmark 默认不用互联网

- 网页会变化；
- 排名会变化；
- 结果无法完全复现；
- 网络故障影响比赛；
- 不利于公平比较 baseline/evolved。

现场可另开 live 搜索 demo，但正式 A/B 仍用固定 corpus。

---

# 22. Docker 化 NOVA

等本地模式稳定后再做。

`Dockerfile` 目标：

```Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.lock
EXPOSE 8000
CMD ["python", "main.py", "serve", "--host", "0.0.0.0", "--port", "8000"]
```

正式实现时：

- 不把 `.env` COPY 入镜像；
- `runtime/` 挂 volume；
- 尽可能固定 base image digest；
- 容器以非 root 用户运行（加分）。

启动：

```bash
docker build -t nova-researchos:demo .
docker run --rm \
  -p 8000:8000 \
  --env-file .env \
  -v ./runtime:/app/runtime \
  nova-researchos:demo
```

---

# 23. 常见问题排查

## 23.1 `ImportError` / openJiuwen 路径变化

做：

```bash
python main.py doctor --sdk
python -m pip show openjiuwen
```

不要在 20 个业务文件里分别加 ImportError fallback。只修 `nova/jiuwen/compatibility.py`。

## 23.2 Agent 一直循环

检查：

- DAG 是否有 cycle；
- max_revision 是否设置；
- Auditor 是否不断要求无法满足的证据；
- tool timeout；
- Agent 是否把自己的消息又发给自己。

## 23.3 UI 看起来卡住

先检查：

```text
GET /api/runs/<id>
GET /api/runs/<id>/events
```

如果 API 有事件、页面没显示，是 WebSocket/JS 问题；如果 API 也没事件，是 backend 问题。

## 23.4 Evidence Graph 全是孤立点

说明 Agent 只生成了 paper list，没有生成结构化 ClaimRecord。先修 claim/evidence pipeline，不要用前端自动补假边。

## 23.5 演进每轮都“提升”

这是危险信号。检查：

- 是否 validation 泄漏；
- 是否候选在修改 evaluator；
- 是否只挑最有利任务；
- 是否失败候选被丢掉；
- 是否模型随机性导致假提升。

## 23.6 新版本更贵但只涨一点

展示 Pareto trade-off，不要强说“全面提升”。可把 production gate 设为成本敏感。

---

# 24. 比赛现场 Demo 推荐流程（6~8 分钟）

### 0:00~0:40：一句话介绍

> “NOVA 不是固定流水线科研助手，而是一支会根据历史失败调整工作方法和团队组成的 AI 科研团队。”

### 0:40~2:10：跑 LitAudit

- 输入研究问题；
- Team Orbit 动态出现 Scout/Auditor；
- Evidence Galaxy 生长；
- 点开一个 conflict claim；
- 展示 Auditor 阻止错误引用。

### 2:10~3:20：跑 ExpDoctor

- 上传已有 demo bundle；
- Analyst 找到两个实验不公平比较；
- Architect 给出最小重跑方案。

### 3:20~4:20：展示历史失败

打开一个 baseline 失败 case：

```text
citation mismatch
contradiction missed
unnecessary large team
```

### 4:20~5:20：展示自演进树

- candidate v1 被拒；
- v2 “contradiction-first” tool policy 通过；
- team policy 在 lit-conflict 任务中提高 deep_lit 模板选择概率。

### 5:20~6:30：Baseline vs Evolved

同一个 hidden test case 双屏：

- fewer severe errors；
- higher contradiction recall；
- cost 没超过门禁；
- team 规模不同。

### 6:30~7:20：openJiuwen

打开 Studio/日志说明：

- live Agent 来自 openJiuwen；
- NOVA Tool 可被 Studio 调用；
- 可映射 JiuwenSwarm Skill。

### 7:20~结束：创新点总结

只说真正实现并验证的：

1. 证据约束科研多 Agent；
2. 动态团队；
3. 受限策略/Skill 自演进；
4. 独立 validation gate；
5. 透明的 evolution provenance。

---

# 25. 最终打包

运行：

```bash
python scripts/export_competition_bundle.py
```

建议生成：

```text
NOVA_Submission/
├─ source/
├─ demo_data/
├─ benchmark_manifest/
├─ docs/
├─ experiment_results/
├─ screenshots/
├─ LICENSE
├─ THIRD_PARTY_NOTICES.md
├─ README.md
└─ SHA256SUMS.txt
```

不要打包：

```text
.env
API keys
.venv
巨大 cache
个人路径
未脱敏日志
```

---

# 26. 复现清单

交给另一个同学，让他不看你电脑完成：

```text
[ ] 创建 Python 3.11 venv
[ ] 安装 requirements.lock
[ ] 配置 .env
[ ] python main.py doctor
[ ] python scripts/build_benchmark.py --seed 20260913
[ ] python main.py demo --task lit
[ ] python main.py serve
[ ] 访问 Web
[ ] 运行 baseline
[ ] 运行 evolve
[ ] 运行 final compare
[ ] 找到 raw results 与图
```

如果这个流程另一台电脑跑不起来，比赛前继续修，不要只在开发者机器上演示。

---

# 27. 推荐的最终部署形态

最务实的比赛方案：

```mermaid
flowchart TB
    Browser[Chrome] --> Nova[FastAPI + Static Web]
    Nova --> SQLite[(SQLite)]
    Nova --> OJ[openJiuwen Core]
    OJ --> API[模型 API]
    Nova --> Files[本地 Benchmark / Corpus]
    Studio[openJiuwen Studio 可选] --> Nova
```

不要为了“高大上”强行引入：Kubernetes、Kafka、Milvus、Neo4j、Redis Cluster。除非你已经熟练并且真正需要，否则这些依赖只会增加比赛现场故障点。

---

# 28. 资料入口

实现时优先查官方当前文档：

- openJiuwen 官网：https://www.openjiuwen.com/
- Core：https://github.com/openJiuwen-ai/agent-core
- PyPI：https://pypi.org/project/openjiuwen/
- JiuwenSwarm：https://github.com/openJiuwen-ai/jiuwenswarm
- DeepSearch：https://github.com/openJiuwen-ai/deepsearch
- Agent Studio：https://github.com/openJiuwen-ai/agent-studio

对第三方科研 Agent，可学习流程和评测方式，但必须查对应 LICENSE：

- The AI Scientist
- Agent Laboratory
- STORM / Co-STORM
- SciAgents

