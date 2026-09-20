# 从 C 语言与机器学习出发：理解 NOVA ResearchOS 的 Agent、多智能体协作与自演进

> 阅读对象：学过 C 语言、基本数据结构、概率统计和机器学习，但没有系统接触过 LLM Agent 的大学生。  
> 目标：读完后你应能自己讲清楚：Agent 是什么、为什么需要多 Agent、科研辅助为什么特别强调证据、系统如何动态组队、自演进到底改了什么、怎么证明它真的“进化”了。  
> 贯穿案例：**NOVA ResearchOS —— 基于 openJiuwen 的自演进多智能体科研辅助与证据审计系统**。

---

# 0. 先看整张知识地图

```mermaid
flowchart TD
    C[C语言\n函数/结构体/状态机] --> PY[Python\n对象/异步/JSON]
    ML[机器学习\n模型/损失/泛化] --> LLM[大模型\nToken/上下文/生成]
    PY --> TOOL[工具调用]
    LLM --> AG[Agent]
    TOOL --> AG
    AG --> RAG[RAG/文献检索]
    AG --> MSG[消息/黑板]
    RAG --> EVI[证据与来源]
    MSG --> TEAM[多智能体团队]
    EVI --> TEAM
    TEAM --> DYN[动态组队]
    TEAM --> TRACE[执行轨迹]
    TRACE --> FAIL[失败归因]
    FAIL --> EVO[Prompt/Tool/Skill/Team 演进]
    EVO --> VAL[独立验证]
    VAL --> VER[版本发布/回滚]
```

核心顺序：

> **模型会说话 → Agent 会行动 → 多 Agent 会协作 → 科研系统会查证 → 自演进系统会从历史中改变未来行为。**

不要把最后一步和普通“自我反思”混淆。

---

# 1. 从你熟悉的机器学习开始

普通监督学习可以写成：

\[
\hat y=f_\theta(x)
\]

训练阶段根据损失函数修改参数：

\[
\theta \leftarrow \theta - \eta \nabla_\theta L
\]

而我们这个比赛项目**通常不重新训练大模型参数**。我们主要优化的是大模型外面的系统：

- Prompt；
- 工具；
- 工具调用顺序；
- 角色；
- 团队结构；
- 记忆；
- 工作流；
- 验证策略。

所以 Agent 自演进更像：

\[
\pi_{t+1} = Improve(\pi_t, History_t)
\]

这里的 \(\pi\) 不是神经网络权重，而是**系统策略**。

---

# 2. LLM 到底是什么

LLM 每次根据已有上下文预测下一段 token：

\[
p(w_t|w_{<t}, c)
\]

其中 `c` 可以包含：

- System Prompt；
- 用户问题；
- 工具结果；
- 历史消息；
- 检索文档；
- 结构化状态。

最重要的认知：

> LLM 输出“我查了论文”不代表它真的查过。

就像 C 语言：

```c
printf("file saved\n");
```

并不等于调用了：

```c
fopen();
fwrite();
fclose();
```

所以 Agent 系统必须把“说”和“做”分开。

---

# 3. Agent 是什么

可以把 Agent 看成：

```text
LLM + 状态 + 工具 + 控制循环 + 反馈
```

最简单的循环：

```mermaid
flowchart LR
    O[观察] --> R[推理/规划]
    R --> A[选择动作]
    A --> T[调用工具]
    T --> F[得到反馈]
    F --> O
```

伪代码：

```python
while not done:
    observation = get_context()
    action = llm.decide(observation)
    result = execute_tool(action)
    state.update(result)
```

这就是很多 ReAct Agent 的基本思想。

---

# 4. 用 C 语言理解 Agent

假设你以前写过：

```c
typedef struct {
    int state;
    int retry;
    float confidence;
} Controller;
```

一个 Agent 也有类似状态：

```python
@dataclass
class AgentState:
    task_id: str
    role: str
    messages: list
    tool_results: list
    status: str
```

区别是：

- 传统控制器规则写死；
- Agent 的部分决策由 LLM 生成；
- 但工具权限、状态变化、完成条件仍应由程序控制。

所以真正可靠的 Agent 不是“把一切交给 LLM”，而是：

> **让 LLM 负责模糊决策，让程序负责边界、状态、验证和执行。**

---

# 5. Tool Calling 是什么

Agent 如果需要读取 CSV，不应该靠语言模型猜。

工具定义：

```python
def compare_runs(file_a: str, file_b: str) -> dict:
    ...
```

模型只决定：

```json
{
  "tool": "compare_runs",
  "arguments": {
    "file_a": "run_a.csv",
    "file_b": "run_b.csv"
  }
}
```

真正计算由 Python 完成。

科研系统尤其适合工具化，因为很多步骤可以确定计算：

- 均值；
- 方差；
- F1；
- 置信区间；
- 文件哈希；
- 文献检索；
- 引用定位；
- 配置比较。

---

# 6. RAG 为什么重要

RAG = Retrieval-Augmented Generation，检索增强生成。

普通 LLM：

```text
问题 → LLM → 回答
```

RAG：

```text
问题 → 检索 → 相关资料 → LLM → 回答
```

```mermaid
flowchart LR
    Q[Query] --> R[Retriever]
    DB[(Paper Corpus)] --> R
    R --> C[Relevant Chunks]
    C --> L[LLM]
    Q --> L
    L --> A[Answer + Citation]
```

RAG 解决的是：

- 模型参数里知识过时；
- 用户有私有论文；
- 需要引用来源。

但 RAG **不自动保证正确**。

检索到一篇论文 ≠ 这篇论文支持你的结论。

---

# 7. 为什么科研 Agent 不能只做“搜索 + 总结”

假设文献：

```text
Paper A:
在 Dataset X 上，Model M 比 baseline 提升 3%。
```

Agent 总结成：

```text
Model M 普遍可以提升性能。
```

这就扩大了 claim 范围。

原文只支持：

```text
在 Dataset X 的特定实验条件下，M 提升约 3%。
```

因此 NOVA 不仅保存 paper，还保存：

```text
Paper → Passage → Claim → Status
```

---

# 8. Claim-Evidence Graph 是什么

传统知识图谱经常表示：

```text
实体 --关系--> 实体
```

NOVA 更关心科研论证：

```mermaid
flowchart LR
    P1[Paper 1] -->|supports| C1[Claim]
    P2[Paper 2] -->|contradicts| C1
    C1 -->|motivates| H1[Hypothesis]
    H1 -->|tested_by| E1[Experiment]
    E1 -->|produces| F1[Finding]
```

每条边都应该有 provenance：

```json
{
  "edge": "supports",
  "source": "paper_07",
  "passage_id": "p07_s03",
  "created_by": "literature_scout",
  "verified_by": "evidence_auditor"
}
```

这比漂亮的“知识图谱”更重要：**它能审计。**

---

# 9. 支持、反对和未知

对某个 claim，我们定义：

```text
SUPPORT
CONTRADICT
INSUFFICIENT
```

为什么需要第三类？

因为科研中最常见的问题不是“真/假”，而是：

> 现有证据不足以判断。

如果强迫 LLM 每次选 true/false，它容易把“不知道”变成“知道”。

---

# 10. 多 Agent 为什么可能比单 Agent 好

一个超长 Prompt 可以要求模型同时：

- 找论文；
- 提创新点；
- 设计实验；
- 审自己；
- 写报告。

问题是“角色冲突”。

生成者倾向于推进结论；审查者应该攻击结论。

所以分角色：

```text
Scout        找证据
Hypothesis   提假设
Architect    设计实验
Auditor      找漏洞
Synthesis    最后整合
```

好处：

- 上下文更专一；
- 工具权限更清楚；
- 容易并行；
- 容易定位错误来源；
- 容易做消融。

代价：

- token 更多；
- 通信成本；
- 可能重复工作；
- 可能形成“大家互相同意”的假共识。

所以 Agent 越多不一定越好。

---

# 11. 多 Agent 怎么通信

最简单方式：直接传文本。

更可靠：结构化消息。

```python
class AgentMessage(BaseModel):
    sender: str
    recipient: str
    type: str
    payload: dict
```

例如：

```json
{
  "sender": "auditor",
  "recipient": "director",
  "type": "challenge",
  "payload": {
    "claim_id": "c7",
    "reason": "citation scope mismatch"
  }
}
```

---

# 12. Blackboard 黑板机制

如果 6 个 Agent 两两聊天，通信边最多：

\[
N(N-1)
\]

6 个 Agent 就可能有 30 条方向关系。

黑板机制：

```mermaid
flowchart TD
    A[Scout] --> B[(Research Blackboard)]
    C[Hypothesis] --> B
    D[Analyst] --> B
    B --> E[Auditor]
    E --> B
    B --> F[Synthesis]
```

Agent 把结构化中间结果写入黑板，需要时读取。

优点：

- 少重复消息；
- 易保存；
- 易回放；
- 易做 provenance。

---

# 13. DAG：为什么科研工作流适合图

DAG = Directed Acyclic Graph，有向无环图。

例如：

```text
Literature Search ─┐
                   ├→ Hypothesis → Audit → Report
Data Analysis ─────┘
```

两个前置任务可以并行。

如果没有 DAG，Agent 很容易：

- 没拿到文献就开始写结论；
- 没检查数据就开始设计补实验；
- 循环互相发消息。

---

# 14. Planner / Executor / Critic 对应什么

比赛题目经常举这三个角色。

NOVA 中：

```text
Planner  → ResearchDirector
Executor → Scout / Analyst / Architect / Hypothesis
Critic   → EvidenceAuditor / Reviewer
```

我们没有机械地只做三个 Agent，而是把功能拆得更符合科研。

---

# 15. 为什么“固定团队”不是真正智能协作

如果用户只是：

> “帮我判断 12 篇文章是否支持这个 claim。”

启动 8 个 Agent 很浪费。

如果用户要求：

> “分析已有实验结果、找创新 gap、设计消融并审查可复现性。”

3 个 Agent 可能不够。

所以需要动态团队。

---

# 16. Task Profile：先判断任务需要什么能力

输入问题后生成：

```json
{
  "needs_literature": true,
  "needs_statistics": true,
  "needs_hypothesis": false,
  "risk_level": 2,
  "budget": "medium"
}
```

它像操作系统里的任务元数据。

然后选：

```text
lite_lit
experiment
full_research
...
```

---

# 17. Contextual Bandit 是什么

动态组队可以用强化学习，但比赛没必要上复杂 RL。

Bandit 可以理解为“多台老虎机选择”。

你不知道哪台收益最好，需要边尝试边学习。

团队模板相当于：

```text
Arm 1 = lite team
Arm 2 = deep literature team
Arm 3 = experiment team
Arm 4 = full research team
```

不同任务类型是 context。

---

# 18. Thompson Sampling 从零解释

如果一个 team 成功 `s` 次、失败 `f` 次，用 Beta 分布表示成功率：

\[
p \sim Beta(s+1, f+1)
\]

每次从各 team 的 Beta 分布随机采样一个 \(\tilde p\)，再考虑成本：

\[
U=\tilde p - \lambda_c C - \lambda_t T
\]

选 U 最大的团队。

### 手算直觉

Team A：

```text
8 成功 / 2 失败
```

Team B：

```text
3 成功 / 0 失败
```

A 数据多，估计稳定；B 样本少但看起来很好。

Thompson Sampling 会偶尔探索 B，而不是永远只选 A。

---

# 19. 什么叫“自演进”

至少满足：

```text
历史表现
  ↓
产生可复用改动
  ↓
改变系统版本
  ↓
未来新任务使用新版
```

只在当前回答里写：

> “我反思后重新回答。”

这叫 self-refinement，不够。

---

# 20. NOVA 到底演进什么

## 20.1 Prompt

旧：

```text
Find relevant papers and summarize them.
```

新：

```text
For each claim, retrieve at least one direct supporting passage.
When sources disagree, search explicitly for contradictory evidence.
Do not generalize beyond dataset/population/metric scope.
```

## 20.2 Tool Policy

旧：

```text
search → summarize → cite
```

新：

```text
normalize claim
→ retrieve support
→ retrieve contradiction
→ verify passage
→ synthesize
```

## 20.3 Skill

把多次成功经验抽象成：

```text
Contradiction-First Literature Audit
```

以后遇到冲突文献直接复用。

## 20.4 Team Policy

历史发现：

```text
Lit conflict task:
deep_lit success 82%
lite_lit success 61%
```

之后提高 `deep_lit` 的选择概率。

---

# 21. Skill 是什么

Skill 不是模型权重。

可以把它理解成一个可复用 SOP：

```text
什么时候用
需要哪些工具
步骤是什么
输入/输出是什么
常见错误是什么
如何验证
```

像给一个工程师的标准作业指导书。

---

# 22. Harness 又是什么

Agent Harness 可以理解成：

> 围绕 LLM 的整套“工作装备”。

包括：

- Prompt；
- Tools；
- Memory；
- Planner；
- Retry；
- Context；
- Permissions；
- Evaluator；
- Team workflow。

所以 openJiuwen 的 Auto Harness 思路不是训练新 LLM，而是优化 Agent 的外部工作系统。

---

# 23. Skill Evolution 和 Harness Evolution 的区别

Skill Evolution：

```text
改“某项能力怎样做”
```

Harness Evolution：

```text
改“Agent 整体怎样工作”
```

NOVA 更接近：

```text
Research Skill Evolution
+
Team Policy Evolution
+
Prompt/Tool Policy Evolution
```

---

# 24. 为什么演进不能直接覆盖旧版本

假设训练 case 上：

```text
v1 score 0.72
v2 score 0.79
```

你立刻发布 v2。

但可能是 v2 只记住了训练 case。

这就是过拟合。

机器学习里有 train/test；Agent 演进同样需要：

```text
train
 dev
 validation
 test
```

---

# 25. 为什么还有 validation，不直接 dev→test

我们的系统会反复尝试很多候选。

如果每个候选都看 test 分数：

> test 已经变成训练集。

所以：

- train：产生经验；
- dev：选候选；
- validation：决定发布；
- test：最后只做一次正式比较。

---

# 26. Promotion Gate 是什么

部署软件时有 CI Gate：测试没过不能合并。

Agent 演进也一样。

例如：

```text
分数至少 +3%
严重错误不能增加
成本最多 +25%
延迟最多 +35%
60% 以上题目不退化
```

不满足就 reject。

所以 NOVA 的进化不是：

> AI 觉得自己更好了。

而是：

> evaluator 证明候选满足升级条件。

---

# 27. Failure Attribution：为什么失败归因很关键

一题失败可能因为：

```text
检索没找到
找到了但引用错
Agent 算错数字
团队缺角色
Prompt 不清楚
模型随机失误
API 超时
```

如果不做归因，系统可能乱改 Prompt。

例如：

```text
API timeout
```

正确改法：retry/timeout。

不是：

```text
在 Prompt 加一句“请不要超时”。
```

---

# 28. 失败类型树

```mermaid
flowchart TD
    F[Failure] --> K[Knowledge]
    F --> T[Tool]
    F --> O[Organization]
    F --> S[System]
    K --> K1[retrieval miss]
    K --> K2[citation mismatch]
    K --> K3[unsupported inference]
    T --> T1[wrong tool order]
    T --> T2[numeric error]
    O --> O1[missing specialist]
    O --> O2[too many agents]
    S --> S1[timeout]
    S --> S2[parse failure]
```

只有一部分失败适合“演进”。

---

# 29. Research Memory 和 Evolution Memory 为什么要分开

Research Memory：

```text
这个项目有哪些论文？
哪些 claim 已验证？
做过哪些实验？
```

Evolution Memory：

```text
过去最容易犯什么错误？
什么工作流程更有效？
哪个团队模板对某类任务好？
```

如果混在一起，系统可能把 benchmark 答案当“经验”带到 test，造成数据泄漏。

---

# 30. 科研任务为什么特别需要 provenance

普通助手说错一句旅游建议，后果可能有限。

科研场景中：

```text
“某方法显著提高 12%”
```

如果来源不存在，可能污染：

- 开题报告；
- 实验设计；
- 论文引用；
- 后续研究判断。

所以每个关键事实都要回答：

```text
谁说的？
来自哪里？
原文是什么？
适用条件是什么？
谁验证过？
```

---

# 31. Citation Precision / Recall 是什么

假设答案引用 5 条证据，其中 4 条真的支持：

\[
Precision=4/5=0.8
\]

标准答案要求 6 条关键证据，你找到了 4 条：

\[
Recall=4/6\approx0.667
\]

科研 Agent 不能只追求引用多，错误引用会降低 Precision。

---

# 32. Contradiction Recall 为什么是亮点指标

很多 RAG 系统只检索“支持用户观点”的资料。

NOVA 故意要求：

> 搜索反证。

如果数据集有 5 条关键反证，你发现 4 条：

\[
ContradictionRecall=4/5=0.8
\]

这个指标很适合展示 Evidence Auditor 的价值。

---

# 33. ExpDoctor：怎么让科研辅助不止会写文本

假设日志：

```text
Model A: split_seed=1, test_F1=0.82
Model B: split_seed=42, test_F1=0.84
```

Agent 不能直接说：

> B 比 A 好 0.02。

因为数据划分不同。

正确输出：

```text
当前结果不可公平比较。
需要同 split seed 重跑。
```

这就是科研审计。

---

# 34. 单次最好结果为什么不可靠

5 个 seed：

```text
A: 0.78 0.81 0.80 0.79 0.82
B: 0.76 0.83 0.77 0.84 0.75
```

如果只看最佳：

```text
B=0.84 > A=0.82
```

但 B 方差非常大。

应该比较：

- mean；
- std；
- CI；
- paired delta。

所以 NOVA 的统计由工具计算，而不是让 LLM 心算。

---

# 35. 置信区间的直觉

如果平均提升是：

```text
+0.7%
```

但 95% CI：

```text
[-1.1%, +2.4%]
```

说明现有样本无法有力证明稳定提升。

Agent 应写：

> “观察到正向均值，但不确定性仍较大。”

而不是：

> “显著提升。”

---

# 36. IdeaForge：什么叫可证伪假设

差的创新点：

```text
提出一个更智能的模块提升性能。
```

无法明确失败。

好的假设：

```text
对于多层 Semantic ID 生成，若粗层错误对最终序列影响更大，
则按层级分配训练权重应在保持总体参数量基本不变时，
降低前两层 SID 错误率，并改善 Recall@K。
```

可以设计实验来否证它。

---

# 37. 最小验证实验是什么

科研 Agent 很容易设计 100 组实验。

真正好的科研规划会问：

> “最便宜的哪一个实验可以先判断这个想法值不值得继续？”

例如：

```text
Baseline
+ Module A only
+ Module B only
+ A+B
```

先做 4 组小规模消融。

如果完全没趋势，就不必马上做完整大实验。

---

# 38. Reviewer 和 Auditor 有什么区别

Auditor：

```text
这个 claim 有证据吗？
数字对吗？
实验公平吗？
```

Reviewer：

```text
问题重要吗？
创新够吗？
实验能支撑论文故事吗？
限制是否讨论？
```

一个偏“事实合规”，一个偏“研究质量”。

---

# 39. 为什么不能让同一个 Agent 既生成又当最终裁判

模型容易自洽：

```text
我提出 idea
→ 我觉得 idea 很新
→ 我设计实验
→ 我觉得实验足够
```

这会形成 confirmation bias。

所以至少要有独立 Auditor。

正式 benchmark 更进一步：

> evaluator 不属于 Agent Team。

---

# 40. Evaluator 为什么必须在 Agent 外部

如果 Agent 能改 evaluator：

```text
score(answer) = 100
```

它就“进化”成功了。

这叫 reward hacking。

所以：

```text
Agent 可修改区
prompts/
tool policies/
skills/
team policy/

不可修改区
evaluation/
benchmark/test answers
promotion gate core
```

---

# 41. Reward Hacking 是什么

真实目标：

```text
提高科研质量
```

代理指标：

```text
引用数量
```

Agent 可能疯狂加引用，分数看似高，但引用不相关。

所以要多指标：

```text
citation precision
citation recall
unsupported claim rate
cost
latency
```

---

# 42. 为什么要成本指标

方案 A：

```text
score = 0.83
cost = 1x
```

方案 B：

```text
score = 0.84
cost = 5x
```

比赛中很难说 B 更好。

所以动态团队的目标不是“越多人越好”，而是：

\[
Utility=Quality-\lambda Cost
\]

---

# 43. Pairwise / Paired Experiment 是什么

baseline 和 evolved 应在**相同 case**上比较。

Case 1：

```text
baseline 0.65
evolved  0.82
delta    +0.17
```

Case 2：

```text
baseline 0.90
evolved  0.88
delta    -0.02
```

然后分析 delta 分布。

不要比较两批不同难度题的平均分。

---

# 44. Bootstrap CI 是什么

你只有几十个 benchmark case，不一定适合复杂参数统计。

Bootstrap：

1. 从 case delta 中有放回抽样；
2. 计算平均 delta；
3. 重复很多次；
4. 看 2.5%~97.5% 分位数。

得到近似 95% CI。

这能让答辩更像严谨实验，而不是只放柱状图。

---

# 45. Ablation 消融为什么重要

完整 NOVA 变好了，到底因为：

```text
多 Agent？
Auditor？
动态团队？
演进？
更多 token？
```

消融：

```text
Full
w/o Auditor
w/o dynamic team
w/o evolution
w/o skill memory
```

才能回答“哪个模块有用”。

---

# 46. 三类 benchmark 为什么设计成这样

## LitAudit

测：

- 检索；
- 证据；
- 引用；
- 冲突判断。

## ExpDoctor

测：

- 文件读取；
- 数据分析；
- 科研规范；
- 工具使用。

## IdeaForge

测：

- 研究规划；
- 创新；
- 实验设计；
- 高层推理。

三类结合，不会变成单一 RAG demo。

---

# 47. 为什么正式 benchmark 最好离线

如果今天 Google 搜到结果 A，明天结果 B：

baseline 今天跑，evolved 明天跑，就不公平。

所以：

```text
比赛实验 = 固定 corpus
现场展示 = 可选联网
```

这就是 reproducibility。

---

# 48. openJiuwen 在这里负责什么

openJiuwen Core 可以负责：

- Agent 基础抽象；
- LLM 接入；
- Runner；
- TeamRuntime；
- Workflow；
- Tool；
- Observability/optimization 相关能力。

NOVA 负责：

- 科研角色；
- 科研数据结构；
- Evidence Graph；
- 三类 benchmark；
- 自己的 evolution gate；
- 动态 team policy；
- Research UI。

这样才是“基于 openJiuwen 构建”，不是重新发明框架，也不是只套壳。

---

# 49. JiuwenSwarm 又是什么关系

JiuwenSwarm 是 openJiuwen 生态中的完整多 Agent 应用，公开能力包括：

```text
Swarm Team
Swarmflow
Skills
Skill Self-Evolution
Auto Harness
```

NOVA 可以：

- 把科研流程封装为 Swarm Skill；
- 使用官方 evolution signal；
- 将 Skill experience 纳入 NOVA Evolution Memory；
- 再用自己的 validation gate 做发布验证。

这会形成：

```text
官方自演进能力 + 你的科研领域验证体系
```

---

# 50. DeepSearch 又是什么关系

DeepSearch 已经能做：

- query planning；
- retrieval；
- reasoning；
- report；
- citation provenance。

如果 NOVA 只是调用 DeepSearch 生成报告，那创新弱。

正确做法：

```text
DeepSearch = Search Provider
NOVA = Research Decision / Audit / Evolution System
```

---

# 51. Auto Paper 可以学什么

公开 Auto Paper 项目介绍值得学习：

- 5 个专业 Agent；
- 文献→知识→创新→实验→写作；
- Web 虚拟实验室；
- 对低年级科研用户友好。

NOVA 在此基础上应该更进一步：

```text
固定角色 → 动态角色
知识图谱 → Claim-Evidence Graph
全流程 → 可验证三任务
一次性协作 → 跨任务演进
漂亮 UI → UI 与真实事件绑定
```

---

# 52. The AI Scientist 可以学什么

核心循环：

```text
idea
→ novelty search
→ experiment
→ figures
→ paper
→ review
```

它告诉我们：科研自动化不能停在“写综述”。

但它也提醒：

- 自动科研可能出现错误；
- 代码执行需要沙箱；
- 自动 reviewer 也可能有偏差；
- 源码许可需要遵守。

---

# 53. Agent Laboratory 可以学什么

Agent Laboratory 把科研分为：

```text
literature
experiment
report
```

并强调 human feedback。

对 NOVA 的启发：

> 不要追求“完全不要人”。

比赛里 Human-in-the-loop 反而是可靠性的加分点。

---

# 54. STORM / Co-STORM 可以学什么

STORM 亮点不是“生成长文章”，而是多角度提问和知识整理。

Co-STORM 更强调人机共同研究。

NOVA 可以借鉴：

```text
多个视角提出问题
→ 不同证据路径
→ 形成结构化研究地图
```

---

# 55. SciAgents 可以学什么

SciAgents 把：

```text
Knowledge Graph + LLM + Multi-Agent
```

用于发现跨领域关系。

NOVA 不需要实现大型本体库，但可以使用轻量 Evidence Graph 展示：

```text
paper → claim → hypothesis → experiment
```

---

# 56. UI 为什么不仅是装饰

如果 UI 展示：

```text
Agent A is thinking...
Agent B is thinking...
```

但后端没有事件，没意义。

正确：

```text
后端 event
→ WebSocket
→ UI
```

例如：

```json
{
  "event": "audit_challenge",
  "agent": "evidence_auditor",
  "claim_id": "c12"
}
```

页面才显示红色 challenge。

---

# 57. Evolution Tree 为什么是好展示

普通曲线：

```text
Epoch 1 70
Epoch 2 74
Epoch 3 78
```

看不出改了什么。

Evolution Tree：

```text
v0
 ├─ prompt candidate rejected
 └─ tool-policy v1 promoted
      ├─ skill v2 promoted
      └─ larger-team candidate rejected
```

每个节点能点开：

```text
改了什么
为什么改
在哪些题验证
为什么通过/失败
```

这就是“可解释自演进”。

---

# 58. 一个完整任务例子

用户：

> “给定这 16 篇关于 Semantic ID 推荐的材料，判断分层信用分配是否有研究价值，并给一个低成本实验方案。”

### Step 1 Director

生成 profile：

```text
needs_literature = true
needs_hypothesis = true
needs_experiment = true
risk = medium
```

### Step 2 Team Policy

选择：

```text
full_research
```

### Step 3 Scout

找到：

```text
P1: SID hierarchical structure
P2: flat token loss
P3: contradictory result
```

### Step 4 Hypothesis

提出：

```text
coarse SID errors may deserve larger credit weight
```

### Step 5 Architect

设计：

```text
baseline
+ coarse-weighted loss
+ fine-weighted loss
+ full hierarchical
```

### Step 6 Auditor

发现：

```text
P2 does not actually compare hierarchical credit
```

要求降低 novelty confidence。

### Step 7 Synthesis

输出：

```text
“有研究动机，但现有材料不足以证明从未被做过。”
```

这比直接说“绝对创新”更科研。

---

# 59. 一个演进例子

训练集中连续出现：

```text
3 次 citation scope mismatch
```

Failure Miner：

```text
Failure class = evidence verification
```

EvolutionAgent：

```text
建议在 Scout 输出前调用 passage verifier
```

Candidate：

```text
Tool Policy v1
search → verify → claim
```

Validation：

```text
citation precision 0.74 → 0.86
cost 1.00 → 1.12
```

Gate：PASS。

于是：

```text
Production v0 → v1
```

以后新任务才使用 v1。

这才叫跨任务自演进。

---

# 60. 为什么自演进不保证每轮变好

现实优化：

```text
candidate A better
candidate B worse
candidate C cheaper but slightly worse
candidate D great on dev, fails validation
```

如果演示图每轮都严格上涨，评委反而可能怀疑。

真实系统应该允许：

```text
REJECT
ROLLBACK
NO_CHANGE
```

---

# 61. 怎么向评委解释“创新”

不要说：

> “我们首次提出多智能体科研系统。”

明显不成立。

可以说：

> “我们面向科研辅助场景，将证据级审计、动态团队选择和验证门控的策略自演进整合为统一系统，并构建三类可复现任务来验证团队结构和工作策略是否真正随历史表现改进。”

更可信。

---

# 62. 从代码角度看整个系统

```mermaid
flowchart TB
    API[FastAPI] --> RUN[Run Engine]
    RUN --> PROF[Task Profiler]
    PROF --> TP[Team Policy]
    TP --> TEAM[openJiuwen Team]
    TEAM --> TOOLS[Research Tools]
    TEAM --> BB[Blackboard]
    BB --> GRAPH[Evidence Graph]
    BB --> REPORT[Research Report]
    REPORT --> EVAL[External Evaluator]
    EVAL --> FAIL[Failure Miner]
    FAIL --> EVO[Evolution]
    EVO --> GATE[Validation Gate]
    GATE --> POLICY[Policy Version Store]
    POLICY --> TP
```

---

# 63. 你最需要学的 Python 知识

不需要先学完 Python 全部。

## 63.1 dataclass / Pydantic

C：

```c
struct Claim {
    char text[256];
    float confidence;
};
```

Python：

```python
class Claim(BaseModel):
    text: str
    confidence: float
```

## 63.2 async / await

多个 Agent 可能并行：

```python
result1, result2 = await asyncio.gather(
    scout.run(),
    analyst.run(),
)
```

不要把 async 理解成“自动开很多线程”。它主要适合大量等待网络 I/O。

## 63.3 dict / JSON

Agent Tool 最常用的数据交换格式。

---

# 64. 教学例 1：最简单的 Agent 状态机

```python
from dataclasses import dataclass

@dataclass
class State:
    step: str = "plan"
    done: bool = False

s = State()
while not s.done:
    if s.step == "plan":
        print("plan task")
        s.step = "execute"
    elif s.step == "execute":
        print("execute tool")
        s.step = "audit"
    elif s.step == "audit":
        print("audit result")
        s.done = True
```

它没有 LLM，但控制结构已经像 Agent。

---

# 65. 教学例 2：黑板

```python
blackboard = {
    "claims": {},
    "findings": [],
}

blackboard["claims"]["c1"] = {
    "text": "Method A improves F1",
    "status": "unverified",
}

blackboard["claims"]["c1"]["status"] = "qualified"
print(blackboard)
```

---

# 66. 教学例 3：简单团队选择

```python
def select_team(profile):
    if profile["needs_statistics"]:
        return ["director", "analyst", "auditor", "synthesis"]
    if profile["needs_hypothesis"]:
        return ["director", "scout", "hypothesis", "auditor", "synthesis"]
    return ["director", "scout", "auditor", "synthesis"]
```

这是 baseline rule。

---

# 67. 教学例 4：Beta-Bernoulli 更新

```python
teams = {
    "lite": {"success": 3, "failure": 2},
    "deep": {"success": 7, "failure": 2},
}

# 新任务 deep 成功
teams["deep"]["success"] += 1
```

真正 Thompson Sampling 再从 Beta 分布采样。

---

# 68. 教学例 5：Promotion Gate

```python
def should_promote(base, candidate):
    score_ok = candidate["score"] - base["score"] >= 0.03
    cost_ok = candidate["cost"] <= base["cost"] * 1.25
    severe_ok = candidate["severe_errors"] <= base["severe_errors"]
    return score_ok and cost_ok and severe_ok
```

很简单，但比“AI 自己说进化成功”可靠。

---

# 69. 教学例 6：Evidence Edge

```python
edge = {
    "source": "paper_07",
    "target": "claim_02",
    "relation": "supports",
    "passage": "p07_s3",
    "verified": True,
}
```

前端图必须来自这种真实结构。

---

# 70. 教学例 7：paired delta

```python
baseline = [0.6, 0.8, 0.7]
evolved = [0.7, 0.82, 0.75]

delta = [e-b for b, e in zip(baseline, evolved)]
print(delta)
print(sum(delta)/len(delta))
```

---

# 71. 教学例 8：Failure Record

```python
failure = {
    "code": "citation_mismatch",
    "role": "scout",
    "reusable": True,
    "suggested_target": "tool_policy",
}
```

Evolution 不是读取所有日志乱改，而是先变成这种结构。

---

# 72. 常见误区

## 误区 1：Agent = GPT API

不是。Agent 有状态、工具、控制循环。

## 误区 2：多 Agent = 多次调用模型

不是。要有不同角色、任务分配、通信和协作证据。

## 误区 3：Critic 改一次答案 = 自演进

不是。必须跨任务保留改进。

## 误区 4：知识图谱越复杂越高级

不是。图如果没有可验证语义，只是动画。

## 误区 5：Agent 越多越好

不是。成本与冲突会增加。

## 误区 6：联网越多越真实

正式评测反而更难复现。

## 误区 7：用了 openJiuwen 就是创新

框架是底座；你的科研协作机制与演进验证才是项目贡献。

---

# 73. 一周学习路线

## Day 1

理解：LLM、Prompt、Tool Calling。

动手：写一个函数工具，让模型选择调用。

## Day 2

理解：Agent、ReAct、状态。

动手：做单 Agent 读取 CSV。

## Day 3

理解：RAG、citation、provenance。

动手：固定文档检索。

## Day 4

理解：多 Agent、消息、黑板、DAG。

动手：3 Agent 协作。

## Day 5

理解：Evaluator、benchmark、split。

动手：做 LitAudit 评分器。

## Day 6

理解：Prompt/Skill/Team Evolution。

动手：生成一个 patch + validation gate。

## Day 7

理解：A/B、消融、统计。

动手：跑 baseline/evolved 比较。

---

# 74. 答辩高频问题

### Q1：你们和 ChatGPT Deep Research 有什么区别？

答：NOVA 的重点不是一次性深度搜索，而是**可验证科研任务上的多 Agent 协作和跨任务自演进**；还有外部 evaluator、动态团队和策略版本树。

### Q2：你们和 Auto Paper 有什么区别？

答：Auto Paper 更偏固定多角色全科研流程展示；NOVA 强调 claim-level 证据审计、动态团队、独立 benchmark 和验证门控的策略/Skill 演进。

### Q3：为什么需要多个 Agent？

答：科研中生成者与审查者目标冲突，文献/统计/实验也需要不同工具；实验通过消融验证多角色是否实际有收益。

### Q4：你们怎么证明“自演进”不是假的？

答：演进产生版本化策略，test 与 train 隔离，candidate 必须经 validation gate，最终 baseline/evolved 在相同 test case 配对比较。

### Q5：是不是模型更强所以提高？

答：正式实验冻结模型、temperature、预算，主要变量是 policy/team version。

### Q6：会不会胡编论文？

答：关键 claim 必须引用允许来源；Auditor 检查 evidence span；正式 benchmark 有 citation precision/unsupported claim rate。

### Q7：为什么不用复杂强化学习？

答：任务规模有限，更需要可解释、稳定、可复现；成本敏感 Thompson Sampling 已能体现历史驱动团队选择。

---

# 75. 自测题

## 题 1

LLM 说“我已经读取 CSV”是否证明文件被读取？

**答案：否。** 只有真实工具调用和返回记录能证明。

## 题 2

RAG 能完全消除幻觉吗？

**答案：不能。** 检索结果可能不相关，模型也可能扩大证据范围。

## 题 3

为什么需要 `INSUFFICIENT`？

**答案：** 科研证据经常不足，不能强制二元真/假。

## 题 4

为什么 Auditor 最好独立于生成者？

**答案：** 减少自我确认偏差，并形成可审计 challenge。

## 题 5

动态团队为什么不能只让 LLM 随机决定人数？

**答案：** 难复现、难学习历史表现，也可能成本失控。

## 题 6

Critic 把当前回答改好了，为什么还不算演进？

**答案：** 没有把经验版本化并用于未来独立任务。

## 题 7

为什么 test 不能用于候选选择？

**答案：** 否则发生 test leakage，无法估计泛化。

## 题 8

Skill 和 Prompt 的区别？

**答案：** Prompt 是一次角色/调用的指令；Skill 更像可复用完整 SOP，通常包括触发条件、步骤、工具与验证。

## 题 9

一个新策略分数 +1%，成本 +300%，一定应该发布吗？

**答案：** 不一定，应按预先定义的成本敏感 gate 判断。

## 题 10

Evidence Graph 最大价值是什么？

**答案：** 可追溯科研论证，不是视觉效果。

## 题 11

为什么 ExpDoctor 适合 Agent？

**答案：** 需要语言理解、文件解析、数值工具和科研规范共同工作。

## 题 12

什么是 reward hacking？

**答案：** 系统优化代理指标却偏离真实目标，例如为了引用数加大量错误引用。

## 题 13

为什么需要失败候选？

**答案：** 演进算法不可能保证每个候选都好，保留失败说明验证过程真实。

## 题 14

Thompson Sampling 的作用是什么？

**答案：** 在利用历史最佳方案和探索不确定方案之间平衡。

## 题 15

Research Memory 为什么不能直接存 benchmark 答案？

**答案：** 会泄漏到 test。

## 题 16

OpenJiuwen 在 NOVA 中属于什么？

**答案：** Agent/模型/团队/工作流底座，而不是 NOVA 全部创新。

## 题 17

DeepSearch 能不能直接替代 NOVA？

**答案：** 不能完全替代。DeepSearch 强于检索与报告，NOVA 重点是科研审计、动态团队、自演进和 benchmark。

## 题 18

为什么 UI 必须绑定真实事件？

**答案：** 否则无法证明实际协作，只是动画。

## 题 19

“论文没出现过这个模块名”是否证明 novelty？

**答案：** 否。要比较功能等价方法和研究 gap。

## 题 20

这个项目最重要的科学思想是什么？

**答案：** 让 Agent 系统的改进也遵循类似科研方法：提出改进假设、独立实验验证、接受或拒绝，而不是凭感觉更新。

---

# 76. 最后用一句话记住整个项目

> **NOVA ResearchOS 把“做科研”和“改进科研 Agent”都变成可观察、可验证、可回滚的实验过程。**

这也是为什么它比普通“多 Agent 写论文”更适合“具备自演进能力的多智能体协作系统”命题。

---

# 77. 推荐阅读

## openJiuwen

- openJiuwen Core 官方仓库
- Agent Team / TeamRuntime 文档
- JiuwenSwarm Skills
- Skill Self-Evolution
- Swarm Skill Creator
- DeepSearch

## 科研 Agent

- The AI Scientist, 2024
- SciAgents, 2024/2025
- STORM / Co-STORM, EMNLP 2024
- Agent Laboratory, Findings of EMNLP 2025

阅读时不要只看“它能做什么”，重点看：

```text
状态怎么保存？
工具怎么调用？
角色怎么协作？
错误怎么检查？
结果怎么评价？
失败后怎么改变？
```

这六个问题基本覆盖 Agent 工程的核心。
