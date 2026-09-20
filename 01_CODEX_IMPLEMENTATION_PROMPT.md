# NOVA ResearchOS：给 Codex 的完整实施规格

> 项目全名：**NOVA ResearchOS —— 基于 openJiuwen 的自演进多智能体科研辅助与证据审计系统**  
> 目标：用于中国国际大学生创新大赛 2026 华为 openJiuwen 企业命题“基于 openJiuwen 构建具备自演进能力的多智能体协作系统”。  
> 文档定位：这是给实现模型（Codex / 其他代码 Agent）的**工程规格书 + 执行提示词**。不要只输出方案，必须按阶段实际创建工程、运行测试、修复问题并生成可演示成品。

---

## 0. 给执行模型的总指令

你是 NOVA ResearchOS 的主实施工程师。用户只希望做少量环境配置，核心架构、目录、代码职责、协议、实验、UI 和验收都已经在本文中确定。除 API Key、模型地址、用户本机权限、网络可用性之外，不要把关键决策反问用户。

必须遵守以下原则：

1. **先完成可验证闭环，再做华丽界面。** 最先跑通“输入科研任务 → 多 Agent 协作 → 工具调用 → 结构化结果 → 独立评分 → 保存轨迹”。
2. **真实使用 openJiuwen。** live 模式中的 Agent、模型调用和团队通信必须通过 openJiuwen SDK 或 JiuwenSwarm；不能只 `import openjiuwen` 后全部自己写。
3. **自演进必须改变未来行为。** 不能把“Critic 让 Executor 当前重写一次”冒充自演进。演进必须产生版本化策略/Skill/团队配置，经独立验证后发布，随后由后续任务真正加载。
4. **不得修改裁判获利。** evaluator、hidden answer、正式 test split、预算限制不可被 Evolution Agent 修改。
5. **不得伪造科研结果。** 演示使用合成/公开数据时明确标注；真实文献必须有来源；不存在的 DOI、引用、实验结果一律不允许生成成“事实”。
6. **禁止将 mock 结果冒充 live 结果。** 没有密钥时允许离线实现与测试，但 run manifest 必须标注 `mode=mock`。
7. **默认不执行任意 LLM 生成 shell。** 实验工具只能执行白名单 Python 模块或预定义命令模板；禁止直接 `eval/exec` 未审计代码。
8. **所有演进都可回滚。** 每个策略版本保存父版本、改动 diff、验证数据、指标和发布时间。
9. **先测试，再宣称完成。** 每完成一个阶段更新 `docs/IMPLEMENTATION_STATUS.md`，记录 PASS / FAIL / NOT_RUN。
10. **最终展示不是“AI 聊天室”。** 页面必须让评委看到：任务结构、Agent 分工、证据链、协作消息、工具动作、失败归因、策略版本树、优化前后对比。

---

## 1. 一句话产品定义

**NOVA ResearchOS 是一间“会成长的 AI 科研团队”：它帮助用户进行文献证据梳理、实验结果诊断和研究方案设计；系统会根据历史失败自动优化角色提示词、工具策略与团队组成，并通过独立验证决定是否升级下一版本。**

核心不是“自动写论文”，而是：

- 能查证；
- 能质疑；
- 能设计；
- 能审计；
- 能从失败中总结可复用科研 Skill；
- 能证明“优化前 vs 优化后”确实发生了可测量变化。

---

## 2. 为什么不直接做普通 Auto Paper

公开作品 **Auto Paper 智能科研实验室** 已经采用 Web 虚拟实验室 + 5 个专业 Agent，覆盖文献调研、知识图谱、创新点、实验方案和论文撰写。我们可以借鉴其“科研实验室视觉形态”和“多角色全流程”思路，但不能把没有明确授权的前端代码或文案直接复制进项目。

NOVA 的差异化重点如下：

| 维度 | 普通科研助手常见做法 | NOVA 必须实现 |
|---|---|---|
| 文献 | 搜索后总结 | **Claim-Evidence Graph**：每条关键结论连接证据、反证与不确定性 |
| Agent | 固定 5 人流水线 | **动态组队**：3/4/5/6 人团队按任务难度与历史表现选择 |
| Critic | 最后点评 | **独立审计 Agent**，可阻止无证据结论进入最终报告 |
| 记忆 | 保存聊天记录 | **Research Memory + Evolution Memory** 分离，保存事实资产与失败经验 |
| 演进 | 当前回答改写 | **版本化 Prompt/Skill/Tool Policy + Team Policy**，验证后发布 |
| 可视化 | 多头像聊天 | **Evidence Galaxy + Team Graph + Evolution Tree + A/B 对比面板** |
| 实验 | 展示几个 demo | 三类基准、固定 seed、hidden answer、配对 A/B 实验 |
| 可信度 | 只看语言质量 | 正确性、证据覆盖、可复现性、成本、延迟同时评分 |

允许学习/复用：

- openJiuwen Core（Apache-2.0）；
- openJiuwen DeepSearch（Apache-2.0）用于研究检索参考；
- JiuwenSwarm 的 Agent Team、Swarm Skill、Skill self-evolution、Auto Harness 思路和公开代码（遵守 Apache-2.0 NOTICE/License）；
- STORM / Agent Laboratory / AI Scientist 的公开论文级设计思想。

禁止：

- 将来源不明的 Auto Paper HTML 直接改名后参赛；
- 去除第三方 License / NOTICE；
- 将别人的模块描述为“本团队原创算法”；
- 使用 AI Scientist 源码时忽略其专门许可和强制披露要求。默认只学习其流程思想，不直接嵌入源码。

---

### 2.1 同类/前辈方案调研后我们具体学什么

| 项目/作品 | 时间与特点 | 值得学习 | NOVA 不照搬的地方 |
|---|---|---|---|
| Auto Paper 智能科研实验室 | 2026，5 个专业 Agent，Web 虚拟实验室，文献→知识图谱→创新→实验→写作 | 产品叙事完整、科研角色直观、可视化易懂 | 公开介绍未给出可直接复用源码许可；且固定 5 Agent、全流程写作本身不再足够新 |
| STORM / Co-STORM | 2024，检索、多视角提问、知识整理、人机协作 | 多视角研究、先构建结构再写报告 | 不把“长报告生成”作为核心创新 |
| The AI Scientist | 2024，idea→实验→写作→自动 review 的闭环 | 自动科研闭环、实验与 review 反馈 | 源码有专门许可；NOVA 默认不复制源码，也不追求无人值守自动发论文 |
| SciAgents | 2024/2025，知识图谱 + 多 Agent 科学发现 | 图结构表达跨证据关系 | 不做重型领域本体；改为轻量、可审计的 Claim-Evidence Graph |
| Agent Laboratory | 2025，literature→experiment→report，强调 human feedback | 阶段化科研工作流、Human-in-the-loop | NOVA 增加跨任务策略演进和动态团队 |
| openJiuwen DeepSearch | 2026，query planning、混合检索、segment provenance、report | 直接学习官方检索/来源追踪工程方法 | 可作为 provider，但 NOVA 的 evaluator、evolution、team policy 必须独立存在 |
| JiuwenSwarm | 2026，Swarm、Swarm Skill、Skill Self-Evolution、Auto Harness | 官方自演进能力、团队 Skill 沉淀 | 不只调用官方 `/evolve` 就宣布创新；NOVA 再加科研 benchmark 和独立 validation gate |
| “灵境造物”科研平台 | 2026，知识获取→方案→筛选→实验→迭代优化 | Skills 原子化、生成-审核-执行闭环、自纠错 | 其材料/化学自动实验过于硬核；NOVA 聚焦通用科研辅助和软件可复现 demo |

调研后的结论：**“自动做科研”已经有人做过，“多 Agent 科研团队”也已经有人做过。真正适合本赛题的亮点，应放在“团队如何随着历史持续改变，以及如何用独立证据证明这种改变有效”。**

---

## 3. 产品形态：NOVA 科研进化舱

页面不是实验室卡通房间，而是一个简洁的未来科研控制台。

### 3.1 主界面五区

```mermaid
flowchart LR
    A[左侧 Research Brief\n目标/材料/任务模式] --> C[中央 Evidence Galaxy\n论文-观点-假设-实验图]
    B[上方 Team Orbit\n当前 Agent 与通信状态] --> C
    C --> D[右侧 Agent Console\n关键动作/证据/质疑]
    C --> E[底部 Evolution Timeline\n失败→归因→候选→验证→发布]
```

### 3.2 视觉原则

- 深色背景、细网格、低饱和蓝紫光；
- 不做无意义粒子特效；
- 所有亮起的节点都必须对应真实事件；
- Agent 节点出现/消失必须对应真实动态组队；
- Evidence Galaxy 的边必须由后端返回的 provenance 数据生成；
- “演进完成”只有在 validation gate PASS 后才显示绿色；
- 可一键切换 **Baseline / Evolved** 双栏对比。

---

## 4. 三类正式任务：保证可复现又像真正科研

系统至少支持三类任务，统一用 `TaskKind` 区分。

### 4.1 Task A：LitAudit 文献证据审计

**输入**：一个研究问题 + 10~30 个离线 paper card（标题、年份、摘要/片段、来源 ID）+ 若干待判断 claim。  
**输出**：研究综述、Claim-Evidence Matrix、支持/反对/未知标签、证据定位、研究空白。

示例：

> “在小样本时序预测中，引入频域特征是否稳定提升性能？请基于给定 16 篇材料判断三个具体 claim，并指出冲突证据。”

独立 evaluator 可精确检查：

- claim 标签是否正确；
- 是否引用了允许的 paper_id；
- 引用是否真正支持该 claim；
- 是否遗漏关键反证；
- 是否把未知写成确定事实。

### 4.2 Task B：ExpDoctor 实验结果诊断

**输入**：`metrics.csv + config.yaml + run.log + experiment_manifest.json`。  
**输出**：结果表、异常诊断、可信结论、必须补做的对照实验、重跑计划。

内置故障可包括：

- 测试集被用于选超参；
- 两个模型使用不同数据划分；
- accuracy 与 macro-F1 混淆；
- 只报告最佳 seed；
- early stopping 指标设置错误；
- 单位/百分比换算错误；
- 模型参数量/延迟漏报；
- 消融实验开关实际没有生效。

Evaluator 通过隐藏标签验证诊断准确率与严重性排序。

### 4.3 Task C：IdeaForge 研究方案与创新点设计

**输入**：研究主题 + 先验文献卡 + 资源预算 + 必须遵守的实验约束。  
**输出**：3 个候选假设、创新矩阵、首选方案、最小验证实验、失败判据、风险与备选路径。

必须区别：

- “新颖”不等于“好听”；
- “论文里没出现同一句话”不等于 novelty；
- 每个创新点必须绑定对应 prior work gap；
- 每个假设必须可证伪；
- 每个实验必须说明 control / variable / metric / success threshold。

此任务的评分采用：

1. 规则检查（必填字段、预算、约束、证据 ID）；
2. 冻结的 judge rubric；
3. 可选人工盲评。

正式 A/B 对比前锁定 rubric，不得事后改评分标准。

### 4.4 可选第四任务：ReproAudit 复现实验审计

用于答辩加分。输入小型项目目录，检查：

- README 与实际参数不一致；
- requirements 缺失；
- seed 未固定；
- 数据路径硬编码；
- 指标生成脚本和论文表格不一致。

这类任务非常适合证明“科研辅助不是只会写文本”。

---

## 5. Agent 角色设计

### 5.1 永久核心角色

#### `ResearchDirectorAgent`

职责：理解任务、判断任务类型与复杂度、生成 DAG、分配预算、调用 TeamPolicy 决定团队模板、整合最终结果。  
禁止：直接伪造文献事实、修改 evaluator、绕过 Auditor。

#### `EvidenceAuditorAgent`

职责：独立审查 claim、引用、实验结论和假设证据；输出结构化 `AuditReport`。  
权限：可否决 `unsupported_claim`、`citation_mismatch`、`test_leakage` 等严重问题。

#### `SynthesisAgent`

职责：将已验证的中间结果写成最终结构化报告。它只能使用黑板中标记为 `verified` 或 `qualified` 的事实对象。

### 5.2 动态专业角色

#### `LiteratureScoutAgent`

- 查询本地 corpus；
- 生成多角度检索 query；
- 去重；
- 给出 paper relevance；
- 不负责做最终 novelty 结论。

#### `HypothesisAgent`

- 从 research gap 产生可证伪假设；
- 生成 hypothesis → evidence → expected observation 映射；
- 主动生成至少一个“为什么可能失败”的反论证。

#### `ExperimentArchitectAgent`

- 设计 baseline、control、ablation、metric 和预算；
- 在 ExpDoctor 中生成重跑计划；
- 不能执行任意 shell。

#### `DataAnalystAgent`

- 调用白名单统计工具；
- 读取 CSV/JSON；
- 计算均值、方差、置信区间、差值；
- 输出机器可验证 JSON，而不是只给自然语言。

#### `ReviewerAgent`

- 模拟严格同行评审；
- 检查 novelty、有效性、实验充分性、复现性；
- 与 Auditor 区别：Reviewer 更关注论文/研究质量，Auditor 更关注证据与事实约束。

### 5.3 离线演进角色

#### `EvolutionAgent`

不参与普通用户任务正文生成。职责：

- 读取失败轨迹；
- 进行错误归因；
- 生成 PromptPatch / ToolPolicyPatch / SkillPatch 候选；
- 提交给验证器，而不是自己决定发布。

#### `EvolutionVerifier`

- 在 development/validation set 上重放候选；
- 计算 paired delta；
- 只有达到门禁才注册新 `PolicyVersion`。

---

## 6. 动态组队机制

不要让所有任务永远启动 8 个 Agent。定义团队模板：

```yaml
team_templates:
  lite_lit:
    roles: [director, literature_scout, evidence_auditor, synthesis]
  deep_lit:
    roles: [director, literature_scout, hypothesis, reviewer, evidence_auditor, synthesis]
  experiment:
    roles: [director, data_analyst, experiment_architect, evidence_auditor, synthesis]
  full_research:
    roles: [director, literature_scout, hypothesis, experiment_architect, data_analyst, reviewer, evidence_auditor, synthesis]
```

### 6.1 初始选择

`TaskProfiler` 先从输入提取：

```json
{
  "task_kind": "lit_audit",
  "needs_literature": true,
  "needs_statistics": false,
  "needs_hypothesis": true,
  "risk_level": 2,
  "material_count": 18,
  "budget_class": "medium"
}
```

然后由规则生成候选模板集合，再由 `TeamPolicy` 在候选中选择。

### 6.2 演进后的 TeamPolicy

使用简单、解释性强的 contextual bandit，不要上复杂 RL。

每个 `(task_bucket, team_template)` 保存：

- success_count；
- failure_count；
- mean_score；
- mean_cost；
- mean_latency。

默认使用成本敏感 Thompson Sampling：

\[
U = \tilde p_{success} - \lambda_c \cdot normalized\_cost - \lambda_t \cdot normalized\_latency
\]

其中 `p_success ~ Beta(success+1, failure+1)`。

正式实验提供两个模式：

- `frozen_baseline`：固定规则选团队；
- `evolved_policy`：加载已训练的 bandit posterior，但在 test 上不再更新。

这样可以明确证明“基于历史表现改进策略”。

---

## 7. 协作协议：每个 Agent 不得自由聊天到失控

### 7.1 黑板对象

所有共享信息通过 `ResearchBlackboard` 保存：

```python
class ResearchBlackboard(BaseModel):
    task_id: str
    objective: str
    plan_nodes: list[PlanNode]
    papers: dict[str, PaperCard]
    claims: dict[str, ClaimRecord]
    hypotheses: dict[str, HypothesisRecord]
    experiment_findings: list[ExperimentFinding]
    audit_findings: list[AuditFinding]
    artifacts: list[ArtifactRef]
    final_status: str
```

不要把整个聊天历史反复塞给每个 Agent。

### 7.2 标准消息结构

```python
class AgentMessage(BaseModel):
    message_id: str
    task_id: str
    sender: str
    recipient: str
    message_type: Literal[
        "assignment", "result", "challenge", "revision_request",
        "evidence", "audit", "handoff", "status"
    ]
    payload: dict
    related_node_ids: list[str] = []
    created_at: datetime
```

### 7.3 DAG 执行示例

```mermaid
flowchart TD
    Q[用户研究问题] --> P[Director: Task Profile + Plan]
    P --> L[Scout: 文献筛选]
    P --> D[Analyst: 数据/实验材料读取]
    L --> G[Hypothesis: gap 与假设]
    D --> X[Experiment Architect: 实验诊断/计划]
    G --> A[Auditor: 证据审计]
    X --> A
    A -->|FAIL| R[针对性修订]
    R --> A
    A -->|PASS/QUALIFIED| S[Synthesis: 最终报告]
```

最大 revision loop 默认 2 次，避免无限自我讨论。

---

## 8. 自演进：项目的核心评分点

NOVA 实现**三条演进通道 + 一个统一发布门禁**。

### 8.1 通道一：Prompt / Skill 演进

失败记录示例：

```json
{
  "failure_code": "citation_mismatch",
  "role": "literature_scout",
  "task_bucket": "lit_audit_conflict",
  "evidence": ["claim_c7 cites p03 but p03 discusses another dataset"],
  "reusable": true
}
```

EvolutionAgent 只能生成受限 patch：

```json
{
  "target": "prompts/literature_scout.md",
  "operation": "insert_rule",
  "anchor": "## Citation rules",
  "content": "Before returning evidence, verify that the cited passage directly supports the exact claim scope, population and metric.",
  "reason": "Repeated citation-scope mismatch in training tasks"
}
```

禁止让 EvolutionAgent 任意编辑整个仓库。

### 8.2 通道二：工具策略演进

可以演进：

- 查询扩展次数；
- 是否先关键词检索再向量检索；
- 是否强制 contradiction search；
- 统计工具调用顺序；
- 何时调用 citation verifier；
- tool retry / timeout；
- 某类任务允许的工具集合。

示例：从“先生成总结，再补引用”演进为“先构造 claim → 找证据 → 验证 → 再总结”。

### 8.3 通道三：团队结构演进

不是让 LLM 随机发明角色，而是：

1. 从有限模板中选择；
2. 记录模板在各任务桶上的成功、成本与延迟；
3. 更新 bandit posterior；
4. 在未来相同任务桶中提高优质模板概率。

可选加分：若某失败模式在训练集重复 >= N 次，允许 EvolutionAgent **提议**新增 Specialist，但必须人工/验证门禁通过后才能加入模板。

### 8.4 Skill Distillation：把成功协作沉淀为科研 Skill

成功轨迹经过压缩生成：

```yaml
skill_id: contradiction_first_literature_review
version: 2
scope: lit_audit/conflicting_evidence
trigger:
  - multiple papers disagree on a metric or condition
steps:
  - normalize claim scope
  - retrieve supporting evidence
  - explicitly retrieve contradicting evidence
  - compare dataset/population/metric differences
  - assign confidence
anti_patterns:
  - majority-vote by paper count
  - treating abstract wording as causal proof
validation_history:
  pass_rate: 0.83
```

这个对象既可以由 NOVA 自己检索加载，也可以在 JiuwenSwarm 集成模式下映射成 Swarm Skill / Skill experience。

### 8.5 统一发布门禁

候选策略不得直接覆盖生产版本。

```mermaid
flowchart LR
    H[训练轨迹] --> F[失败归因]
    F --> C[生成候选 patch]
    C --> D[Dev 选择]
    D --> V[Validation 重放]
    V --> G{Gate}
    G -->|通过| P[发布 Policy vN+1]
    G -->|失败| K[保留 vN]
    P --> T[冻结后 Test A/B]
```

门禁默认条件：

```text
primary_score_delta >= +0.03
AND severe_error_rate 不升高
AND cost_ratio <= 1.25
AND latency_ratio <= 1.35
AND 至少 60% validation tasks 不退化
```

阈值集中放在 `config/evolution.yaml`，正式 test 开始后锁定。

---

## 9. 三层记忆

### 9.1 Task Memory

只服务当前 run：计划、消息、工具结果、临时证据。

### 9.2 Research Memory

跨任务但属于科研项目资产：

- paper cards；
- verified claims；
- research gaps；
- experiment findings；
- 用户确认过的研究偏好。

必须带 provenance 与项目 namespace。

### 9.3 Evolution Memory

只存可复用操作经验：

- 失败模式；
- 成功修复；
- policy 版本；
- skill 版本；
- team template 统计。

**Research Memory 不得直接成为测试答案库。** 正式 benchmark 使用独立 namespace，并在 test 时禁止检索 train ground truth。

---

## 10. 最终目录结构

Codex 必须尽量按以下结构创建，不要把所有逻辑塞进 `main.py`。

```text
nova-researchos/
├─ main.py
├─ pyproject.toml
├─ requirements.lock                 # 实际安装后生成
├─ .env.example
├─ README.md
├─ LICENSES.md
├─ THIRD_PARTY_NOTICES.md
├─ config/
│  ├─ app.yaml
│  ├─ models.example.yaml
│  ├─ agents.yaml
│  ├─ teams.yaml
│  ├─ tools.yaml
│  ├─ evolution.yaml
│  └─ benchmarks.yaml
├─ prompts/
│  ├─ research_director.md
│  ├─ literature_scout.md
│  ├─ evidence_auditor.md
│  ├─ hypothesis.md
│  ├─ experiment_architect.md
│  ├─ data_analyst.md
│  ├─ reviewer.md
│  ├─ synthesis.md
│  └─ evolution_agent.md
├─ nova/
│  ├─ __init__.py
│  ├─ settings.py
│  ├─ schemas/
│  │  ├─ task.py
│  │  ├─ message.py
│  │  ├─ research.py
│  │  ├─ evidence.py
│  │  ├─ evolution.py
│  │  └─ api.py
│  ├─ agents/
│  │  ├─ base.py
│  │  ├─ director.py
│  │  ├─ literature_scout.py
│  │  ├─ evidence_auditor.py
│  │  ├─ hypothesis.py
│  │  ├─ experiment_architect.py
│  │  ├─ data_analyst.py
│  │  ├─ reviewer.py
│  │  ├─ synthesis.py
│  │  ├─ evolution_agent.py
│  │  └─ registry.py
│  ├─ jiuwen/
│  │  ├─ sdk_probe.py
│  │  ├─ model_adapter.py
│  │  ├─ agent_adapter.py
│  │  ├─ team_runtime.py
│  │  ├─ runner_adapter.py
│  │  └─ compatibility.py
│  ├─ orchestration/
│  │  ├─ task_profiler.py
│  │  ├─ planner.py
│  │  ├─ dag.py
│  │  ├─ scheduler.py
│  │  ├─ team_policy.py
│  │  ├─ blackboard.py
│  │  ├─ budget.py
│  │  └─ run_engine.py
│  ├─ research/
│  │  ├─ claim_engine.py
│  │  ├─ evidence_graph.py
│  │  ├─ novelty_matrix.py
│  │  ├─ hypothesis_engine.py
│  │  └─ report_builder.py
│  ├─ tools/
│  │  ├─ registry.py
│  │  ├─ corpus_search.py
│  │  ├─ paper_lookup.py
│  │  ├─ passage_verifier.py
│  │  ├─ csv_stats.py
│  │  ├─ experiment_reader.py
│  │  ├─ constraint_checker.py
│  │  ├─ safe_python.py
│  │  └─ artifact_writer.py
│  ├─ evolution/
│  │  ├─ failure_miner.py
│  │  ├─ attribution.py
│  │  ├─ patch_schema.py
│  │  ├─ prompt_optimizer.py
│  │  ├─ tool_policy_optimizer.py
│  │  ├─ skill_distiller.py
│  │  ├─ candidate_runner.py
│  │  ├─ promotion_gate.py
│  │  ├─ version_store.py
│  │  └─ rollback.py
│  ├─ evaluation/
│  │  ├─ common.py
│  │  ├─ lit_audit_eval.py
│  │  ├─ exp_doctor_eval.py
│  │  ├─ idea_forge_eval.py
│  │  ├─ paired_compare.py
│  │  └─ report_metrics.py
│  ├─ datasets/
│  │  ├─ generator.py
│  │  ├─ split.py
│  │  ├─ manifest.py
│  │  └─ validators.py
│  ├─ storage/
│  │  ├─ db.py
│  │  ├─ models.py
│  │  ├─ repositories.py
│  │  ├─ event_store.py
│  │  └─ artifact_store.py
│  ├─ api/
│  │  ├─ app.py
│  │  ├─ tasks.py
│  │  ├─ runs.py
│  │  ├─ evolution.py
│  │  ├─ benchmarks.py
│  │  ├─ websocket.py
│  │  └─ studio_tools.py
│  └─ cli/
│     ├─ doctor.py
│     ├─ run.py
│     ├─ benchmark.py
│     ├─ evolve.py
│     └─ export.py
├─ web/
│  ├─ index.html
│  ├─ css/
│  │  ├─ tokens.css
│  │  ├─ layout.css
│  │  └─ components.css
│  └─ js/
│     ├─ app.js
│     ├─ api.js
│     ├─ state.js
│     ├─ evidence_galaxy.js
│     ├─ team_orbit.js
│     ├─ timeline.js
│     ├─ evolution_tree.js
│     ├─ compare_view.js
│     └─ report_view.js
├─ data/
│  ├─ demo/
│  ├─ benchmark/
│  │  ├─ train/
│  │  ├─ dev/
│  │  ├─ validation/
│  │  └─ test/
│  └─ corpora/
├─ runtime/
│  ├─ db/
│  ├─ runs/
│  ├─ artifacts/
│  ├─ policies/
│  └─ cache/
├─ scripts/
│  ├─ generate_demo_data.py
│  ├─ build_benchmark.py
│  ├─ run_baseline.py
│  ├─ run_evolution.py
│  ├─ run_ab_test.py
│  └─ export_competition_bundle.py
├─ tests/
│  ├─ unit/
│  ├─ integration/
│  ├─ contract/
│  └─ regression/
└─ docs/
   ├─ IMPLEMENTATION_STATUS.md
   ├─ SDK_COMPATIBILITY.md
   ├─ ARCHITECTURE.md
   ├─ EXPERIMENT_PROTOCOL.md
   ├─ ATTRIBUTION.md
   └─ DEMO_SCRIPT.md
```

---

## 11. 逐文件实现要求

### 11.1 根目录

#### `main.py`

只做 CLI 分派，不写业务逻辑。支持：

```bash
python main.py doctor
python main.py serve
python main.py demo --task lit
python main.py benchmark --policy baseline
python main.py evolve --epochs 3
python main.py compare --baseline v0 --candidate v3
python main.py export
```

#### `pyproject.toml`

- Python `>=3.11,<3.14`；
- 固定核心依赖上限，避免自动升级 breaking change；
- 开发依赖包含 pytest、ruff；
- 不自动安装浏览器或大模型。

### 11.2 `nova/schemas/`

所有跨模块对象都用 Pydantic，严禁 Agent 间传递不可验证随意文本作为唯一数据格式。

核心 Schema 至少包括：

```python
TaskSpec
TaskProfile
PlanNode
AgentMessage
PaperCard
EvidenceSpan
ClaimRecord
HypothesisRecord
ExperimentFinding
AuditFinding
ResearchReport
RunManifest
FailureRecord
PromptPatch
ToolPolicyPatch
SkillVersion
TeamPolicyState
PolicyVersion
EvaluationResult
```

### 11.3 `nova/jiuwen/sdk_probe.py`

运行时探测真实安装 SDK：

- `importlib.metadata.version("openjiuwen")`；
- 检查 `BaseAgent` / `AgentCard`；
- 检查 `TeamRuntime`、`BaseTeam`、`CommunicableAgent` 是否存在；
- 检查 `Runner.run_agent`；
- 检查模型配置类和 `invoke` 签名；
- 输出 JSON 到 `runtime/sdk_probe.json`。

**不能把本文看到的 develop 分支接口当成用户本机一定存在。**

### 11.4 `model_adapter.py`

统一封装：

```python
async def invoke_model(role, messages, schema=None, temperature=None) -> ModelCallResult
```

保存：模型名、provider、token、latency、request_id、重试次数。

### 11.5 `agent_adapter.py`

定义 NOVA 角色和 openJiuwen Agent 的桥接层。live 模式必须实际经过 SDK Agent；mock 模式只能用于测试。

### 11.6 `team_runtime.py`

优先使用当前 SDK 的 `TeamRuntime` / 可通信 Agent。实现：

- role card 注册；
- provider lazy factory；
- session 隔离；
- P2P message；
- lifecycle start/stop；
- event mirror 到 NOVA EventStore。

如果当前 PyPI 版本接口不同，全部差异留在 `nova/jiuwen/`，不要污染业务层。

### 11.7 `task_profiler.py`

纯结构化分类。输出任务类型、风险、所需能力、材料规模、预算等级。可由规则 + LLM 共同实现，但最终必须 schema validate。

### 11.8 `planner.py`

根据 profile 生成 DAG。节点必须标注：

- owner capability；
- dependencies；
- expected output schema；
- retry limit；
- cost budget；
- verification requirement。

### 11.9 `scheduler.py`

只调度依赖已满足节点；允许互不依赖的 Scout/Analyst 并行；有 `asyncio.Semaphore` 控制并发。

### 11.10 `team_policy.py`

实现 baseline rule + Thompson sampling 两套策略。必须能：

- `select_team(profile, frozen=True)`；
- `update(training_result)`；
- serialize/deserialize；
- 输出解释：为什么选这个 team。

### 11.11 `blackboard.py`

所有 Agent 的共享事实入口。提供乐观并发版本号，更新 claim 时保存 `source_agent` 和 provenance。

### 11.12 `corpus_search.py`

MVP 先实现可复现离线检索：

- BM25/简单 TF-IDF 任一；
- 可选 embedding 插件；
- query expansion；
- top-k；
- corpus namespace。

联网文献搜索作为插件，不作为 benchmark 必需条件。

### 11.13 `passage_verifier.py`

给 claim + passage，输出：`supports / contradicts / insufficient` + confidence。benchmark 模式优先使用数据集标注验证，live 模式可用 LLM 辅助。

### 11.14 `csv_stats.py`

只提供明确函数：

- describe；
- group_mean_std；
- paired_delta；
- bootstrap_ci；
- check_missing；
- check_duplicates；
- compare_runs；
- compute_effect_size。

Agent 不得自己“心算”正式统计值。

### 11.15 `experiment_reader.py`

读取 experiment bundle，检查 schema、文件哈希和字段一致性，不执行训练。

### 11.16 `safe_python.py`

加分功能：允许执行项目内预注册分析脚本，不接受原始用户 shell。白名单模块名 → 固定 callable。

### 11.17 `claim_engine.py`

从 Agent 结果构造 ClaimRecord：

```json
{
  "claim_id": "c12",
  "text": "...",
  "scope": "...",
  "status": "qualified",
  "supporting_evidence": ["p07:s2"],
  "contradicting_evidence": ["p11:s1"],
  "confidence": 0.71
}
```

### 11.18 `evidence_graph.py`

生成前端图 JSON：

- node types: paper, claim, hypothesis, experiment, finding；
- edge types: supports, contradicts, motivates, tests, derived_from；
- 每条 edge 带 source/provenance。

### 11.19 `failure_miner.py`

从 evaluator + audit + run events 提取失败，不允许仅靠关键词。输出 `FailureRecord`。

### 11.20 `attribution.py`

归因到：

- prompt；
- tool ordering；
- missing specialist；
- budget；
- retrieval；
- schema/parse；
- model stochasticity；
- external failure。

只对“可复用且可修改”的失败产生演进候选。

### 11.21 `prompt_optimizer.py`

生成**受限 diff**，不得重写 evaluator，也不得加入 test answer。Patch 应能 dry-run、apply、rollback。

### 11.22 `skill_distiller.py`

将多次成功策略抽象成 Skill；至少 2 个独立成功样本才允许提议。保存来源 run IDs。

### 11.23 `promotion_gate.py`

读取 validation paired metrics，决定 promote/reject。必须输出机器可读理由。

### 11.24 `lit_audit_eval.py`

至少返回：

```text
claim_accuracy
citation_precision
citation_recall
contradiction_recall
unsupported_claim_rate
format_validity
```

### 11.25 `exp_doctor_eval.py`

至少：

```text
issue_micro_f1
severe_issue_recall
numeric_accuracy
rerun_plan_constraint_pass
false_alarm_rate
```

### 11.26 `idea_forge_eval.py`

至少：

```text
constraint_pass
prior_work_grounding
falsifiability
experiment_completeness
novelty_risk_awareness
judge_score
```

### 11.27 `paired_compare.py`

同一个 test case、同一个 seed 计划、同预算比较 baseline/candidate。输出每题 delta、bootstrap CI、win/tie/loss。

### 11.28 `storage/`

SQLite 保存元数据；大 artifacts 存文件。数据库表至少：

```text
tasks
runs
agent_events
messages
tool_calls
claims
artifacts
evaluation_results
failures
policy_versions
skill_versions
team_policy_stats
```

### 11.29 `api/`

FastAPI。核心接口：

```text
POST /api/tasks
POST /api/tasks/{id}/run
GET  /api/runs/{id}
GET  /api/runs/{id}/events
GET  /api/runs/{id}/graph
GET  /api/runs/{id}/report
POST /api/evolution/train
GET  /api/evolution/versions
POST /api/evolution/{version}/promote
POST /api/benchmark/run
GET  /api/benchmark/compare/{experiment_id}
WS   /ws/runs/{id}
```

`studio_tools.py` 提供适合 openJiuwen Studio 接入的少量 HTTP Tool：

- `nova_submit_research_task`
- `nova_get_run_status`
- `nova_get_research_report`
- `nova_get_evolution_summary`

### 11.30 `web/`

不用重型前端框架，先保证比赛现场一条命令启动。使用原生 HTML/CSS/JS + SVG/Canvas。

必须实现：

1. Research Brief 输入区；
2. Agent Team 真实状态；
3. Evidence Galaxy；
4. Agent event timeline；
5. 最终研究报告；
6. Evolution Tree；
7. Baseline/Evolved 对比；
8. 指标卡：score/cost/latency/severe errors。

---

## 12. openJiuwen 集成策略

### 12.1 当前事实边界

截至 2026-09-13，公开渠道可看到 openJiuwen Core 近期发行，并要求 Python `>=3.11,<3.14`。官方 develop 文档已有 `TeamRuntime`、`CommunicableAgent`、Agent Team 及异步通信示例；JiuwenSwarm 支持 Swarm、Skill 自演进、Swarm Skill 与 Auto Harness。

**但实现必须以实际安装版本为准。**

### 12.2 两种运行后端

#### Backend A：`agent_core_native`

比赛主线建议默认：

- openJiuwen Core Agent；
- TeamRuntime / BaseTeam；
- NOVA 自己的 orchestrator/evolution/evaluator；
- 便于体现“我们做了系统创新”。

#### Backend B：`jiuwenswarm_bridge`

加分/演示：

- 将 NOVA 的 Research Skill 转换成 Swarm Skill；
- 调用 JiuwenSwarm team；
- 展示官方 skill evolution 与 NOVA validation gate 的组合。

不要让两个后端同时成为 MVP 前置依赖。

### 12.3 DeepSearch 的关系

可选用 openJiuwen DeepSearch 做联网检索 provider；NOVA 仍负责：

- claim/evidence 数据结构；
- contradiction audit；
- 动态 team；
- benchmark；
- evolution；
- UI。

所以即使接入 DeepSearch，也不能变成“给 DeepSearch 套个壳”。

---

## 13. 数据集与实验设计

### 13.1 数据划分

```text
train        用于产生历史轨迹与演进候选
 dev         候选快速筛选
 validation  发布门禁
 test        最终 A/B；完成后禁止更新策略
```

每类任务至少：

- train 20；
- dev 8；
- validation 10；
- test 12。

资源不足时可以减小，但三类都要存在且 test 独立。

### 13.2 生成式数据必须可验证

`build_benchmark.py --seed 20260913` 生成 manifest：

```json
{
  "benchmark_version": "1.0",
  "seed": 20260913,
  "cases": [...],
  "split_hashes": {...},
  "generator_commit": "..."
}
```

### 13.3 主实验

至少比较：

- S0：Single Agent；
- S1：固定 4-Agent，无演进；
- S2：动态组队，无演进；
- S3：动态组队 + Prompt/Tool Evolution；
- S4：完整 NOVA（再加 Skill Distillation / Team Policy）。

重点不是强行 S4 每项最高，而是展示：

- 哪些任务受益；
- 成本变化；
- 错误类型变化；
- 团队结构如何发生变化。

### 13.4 消融

```text
w/o Evidence Auditor
w/o contradiction search
w/o dynamic team
w/o prompt evolution
w/o tool policy evolution
w/o research skill memory
```

### 13.5 正式结果禁止手填

所有表格/图由 `evaluation/report_metrics.py` 从 raw run records 生成。

---

## 14. Demo 数据设计

内置一个强展示案例：

**主题：Semantic ID 生成式推荐是否需要层级信用分配？**

仅使用项目自带的合成/公开片段卡，不默认联网。材料中故意包含：

- 两篇支持层级建模；
- 一篇结论只适用于另一类生成模型；
- 一篇结果与主流结论冲突；
- 一条引用看似相关但实际上不支持核心 claim；
- 一个实验日志包含“消融开关未真正生效”。

这样用户可以现场演示：

1. Scout 搜索；
2. Hypothesis 提出方向；
3. Auditor 抓到引用范围错误；
4. Experiment Analyst 抓到无效消融；
5. Baseline 首轮失败；
6. Evolution 从失败总结“先验证开关/先搜反证”的 Skill；
7. 新版本在另一批 case 上减少同类错误。

注意：Demo 中出现的论文内容必须明确标“教学合成卡”或真实来源，不得混淆。

---

## 15. 前端具体实现

### 15.1 Team Orbit

圆环展示角色节点：

- 灰：未激活；
- 呼吸边框：正在执行；
- 实线箭头：真实 P2P message；
- 虚线箭头：黑板依赖；
- 红徽标：Auditor challenge；
- 绿徽标：verified。

### 15.2 Evidence Galaxy

节点大小表示“连接 claim 数”，不是随意美术值。点击 paper 展开：

- title；
- source；
- evidence span；
- related claims；
- support/contradict；
- confidence。

### 15.3 Evolution Tree

每个节点代表 PolicyVersion：

```text
v0 baseline
 ├─ v1 prompt patch [rejected]
 ├─ v2 tool policy [promoted]
 │   └─ v3 skill distilled [promoted]
 └─ v4 bigger team [rejected: cost]
```

点击显示 diff 与 validation score。

### 15.4 Compare View

同一 case 左右对比：

- team members；
- steps；
- claim errors；
- citation errors；
- cost；
- latency；
- final score。

---

## 16. 安全与科研诚信

必须实现：

- API key 不落日志；
- 用户文件只在授权目录；
- 所有联网来源保存 URL/时间；
- 不生成“已做实验”措辞，除非工具确实执行并产生 artifact；
- 任何论文草稿功能必须保留可追溯引用；
- 需要人工确认的最终科研决定标注 `human_review_recommended=true`；
- 生成研究假设时显示“建议，不代表已验证科学结论”。

---

## 17. 测试要求

### 17.1 单元测试

至少覆盖：

- Schema validation；
- DAG cycle rejection；
- team selection；
- bandit serialization；
- evidence graph edge validation；
- prompt patch apply/rollback；
- promotion gate；
- cost accounting；
- benchmark split isolation。

### 17.2 集成测试

1. mock 4-Agent full run；
2. openJiuwen Agent echo run；
3. openJiuwen Team message round trip；
4. LitAudit end-to-end；
5. ExpDoctor end-to-end；
6. evolution candidate → validation → promote/reject；
7. WebSocket event stream；
8. restart 后仍能查看历史 run。

### 17.3 防作弊测试

- Evolution 试图写 evaluator → 拒绝；
- 读取 test answer → 拒绝；
- prompt 中出现 hidden answer ID → 失败；
- test 阶段调用 `update_team_policy` → 失败。

---

## 18. 分阶段实施顺序

### P0 环境与 SDK 探针

验收：`python main.py doctor` 输出 JSON；生成 `SDK_COMPATIBILITY.md`。

### P1 Schema + Storage + Event

验收：SQLite 初始化；Pydantic 全测试 PASS。

### P2 三类 Tool + Evaluator

先不用 LLM，使用固定 fixture 验证评分器正确。

### P3 单 Agent + 黑板闭环

先跑一个 ResearchDirector + 工具 + report。

### P4 openJiuwen 多 Agent

至少 Director → Specialist → Auditor 三个真实 Agent 通信成功。

### P5 动态 Team + 三类任务

三种 task 都能完整运行并保存 graph/events/report。

### P6 Evolution v1

实现 failure → patch → validation → promote/reject。

### P7 Skill + Team Policy Evolution

实现 skill distillation 与 Thompson sampling。

### P8 Web 科研进化舱

全部视图使用真实 API 数据。

### P9 Benchmark

完成 S0~S4 / 消融的可复现实验脚本。

### P10 Studio/JiuwenSwarm 与比赛打包

完成 openJiuwen Studio 工具接入、可选 Swarm Skill、部署说明、Demo Script。

---

## 19. 最终验收标准

只有全部满足才可以把项目标记为 COMPLETE：

- [ ] 至少 3 类不同功能 Agent；
- [ ] live 模式实际用 openJiuwen；
- [ ] 至少 3 类可复现任务；
- [ ] 动态 Agent 数量/角色真实变化；
- [ ] Prompt 或 Tool Policy 至少一种发生真实版本升级；
- [ ] 使用历史表现更新 TeamPolicy；
- [ ] 有 baseline vs evolved 同题配对实验；
- [ ] 有失败的演进候选，不能所有候选都神奇通过；
- [ ] 可视化协作过程；
- [ ] 可视化 evolution tree；
- [ ] Evidence Graph 中的边有 provenance；
- [ ] benchmark test 隔离；
- [ ] 结果可一键导出；
- [ ] License 与 Attribution 完整。

---

## 20. 给 Codex 的实际启动提示词

将本文件放在项目根目录后，输入：

```text
请完整阅读 01_CODEX_IMPLEMENTATION_PROMPT.md，并把它视为不可忽略的工程规格书。

你要实际实现 NOVA ResearchOS，而不是只给方案或伪代码。
按 P0→P10 顺序开发，每完成一个阶段就运行对应测试、修复错误，并更新 docs/IMPLEMENTATION_STATUS.md。

关键要求：
1. live 模式必须真实调用 openJiuwen；先探测实际安装版本和 API，禁止凭记忆编造接口。
2. 先实现三类 benchmark、工具、独立 evaluator 和最小多 Agent 闭环，再实现自演进和前端。
3. 自演进必须产生版本化的 prompt/tool/skill/team policy，并经过 validation gate 后才发布；test 集禁止参与演进。
4. 前端所有 Agent 状态、Evidence Graph、消息箭头、演进树和 A/B 指标都必须来自真实后端事件，禁止纯动画假装运行。
5. 不要执行模型生成的任意 shell；实验分析只允许白名单工具。
6. 没有 API Key 时完成离线、mock 和 SDK 非模型测试，并明确标 NOT_RUN_NO_CREDENTIALS；不要伪造 live 成功。
7. 不要未经许可自动 pip install/升级，不要自动发起大批收费调用。
8. 遇到接口差异，把兼容逻辑封装在 nova/jiuwen/，不要破坏业务层。
9. 参考开源项目时保留 License/NOTICE 和 docs/ATTRIBUTION.md，不复制来源不明的 Auto Paper HTML。
10. 从检查当前目录、Python 版本和 openJiuwen 实际安装状态开始。
```

---

## 21. 参考与设计依据

建议实现者核对这些公开资料的当前版本：

- openJiuwen Core: https://github.com/openJiuwen-ai/agent-core
- openJiuwen / PyPI: https://pypi.org/project/openjiuwen/
- JiuwenSwarm: https://github.com/openJiuwen-ai/jiuwenswarm
- JiuwenSwarm Skill Self-Evolution: `docs/en/SkillSelfEvolution.md`
- openJiuwen DeepSearch: https://github.com/openJiuwen-ai/deepsearch
- Auto Paper 智能科研实验室公开项目介绍：TRAE 中文社区对应帖子
- The AI Scientist: https://github.com/SakanaAI/AI-Scientist （注意专门许可，不默认复制代码）
- Agent Laboratory: https://github.com/SamuelSchmidgall/AgentLaboratory
- STORM/Co-STORM: Stanford knowledge-storm
- SciAgents: multi-agent scientific discovery / graph reasoning

在 README 中应诚实表述：**NOVA 的创新是针对本命题构建的“证据约束科研工作流 + 动态团队 + 受限双层自演进 + 可验证基准与可解释演进可视化”的系统组合与实现，不声称首次发明多智能体、科研 Agent、知识图谱或 Prompt 自动优化。**
