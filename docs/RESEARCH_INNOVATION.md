# NOVA 研究创新说明：证据风险驱动的任务内协作升级

更新：2026-09-20。本文区分 **已实现机制**、**教学合成验证** 与 **尚待验证的论文假设**。它不是论文结果稿。

## 给非工程背景读者的一句话解释

旧系统在看见文献之前就决定是否带上审稿 Agent。新候选机制先让检索 Agent 工作，再观察证据状态：若出现尚未处理的反证或缺少支持，才临时请 Reviewer 进入团队核验；所有决策理由、Agent 加入与否、修订及额外成本都有运行记录。历史失败只用于提出候选门槛；开发集筛选、独立验证集把关，测试集不参与优化。

## 文献对照与不能声称的“新意”

| 已有研究（原始论文） | 已覆盖的想法 | NOVA 不能再称为首创 |
|---|---|---|
| [Reflexion, NeurIPS 2023](https://papers.neurips.cc/paper_files/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html) | 将任务反馈写成反思记忆，改进后续尝试 | “Agent 从失败中学习” |
| [Voyager, 2023](https://arxiv.org/abs/2305.16291) | 可复用技能库与长期探索 | “经验／Skill 库” |
| [DyLAN, COLM 2024](https://openreview.net/pdf?id=XII0Wp1XA9) | 任务相关的 Agent 选择及动态交互 | “动态组队”本身 |
| [ADAS, 2024](https://arxiv.org/abs/2408.08435)；[AFlow, ICLR 2025](https://openreview.net/pdf?id=z5uVAKwmjf) | 自动设计 Agent 和搜索工作流 | “自动演化流程”本身 |
| [BAMAS, AAAI 2026](https://ojs.aaai.org/index.php/AAAI/article/view/40226) | 预算约束下选择 Agent 和协作拓扑 | “成本敏感团队”本身 |
| [Co-Scientist, Nature 2026](https://doi.org/10.1038/s41586-026-10644-y) | 多 Agent 科研假设生成、反思、排序、演化 | “科研多智能体”本身 |
| [High-Confidence Policy Improvement, ICML 2015](https://proceedings.mlr.press/v37/thomas15.pdf) | 候选政策部署前的高置信评估 | “先验证再上线”本身 |

**待检验的具体研究主张**：在科研证据审计中，以“当前 Claim–Evidence 状态和失败类型”为条件，进行可解释的**任务内**专家增援，并把角色加入的边际质量收益、严重错误与成本交给独立验证门控，是否比任务前固定团队或无条件增加 Reviewer 有更好的质量—成本前沿。此主张是可证伪的研究假设，不是已经证明的领先算法；文献覆盖仍需持续更新。

可用的论文工作标题是 *Risk-Gated Collaboration for Auditable Scientific Research Agents*。主问题应预注册为：RQ1，任务内证据风险能否预测 Reviewer 的真实边际价值？RQ2，风险触发团队能否在**同预算**下优于静态深队与无条件 Reviewer？RQ3，历史失败导出的候选门槛能否跨数据集／模型泛化而不增加严重错误？若 RQ2/RQ3 为否，不应以仅有的界面或合成分数声称算法创新成立。

## 已落地的机制

1. `TaskProfiler` 和原 `TeamPolicy` 仍提供初始团队。LitAudit 的候选协作策略从最小四人团队开始。
2. `LiteratureScout` 产出 Claim 与检索材料之后，新增的 `review` DAG 节点计算证据风险。分数为可观察信号的最大值：未处理反证 0.85、无支持 0.55、弱引用 0.45、低置信 0.35；默认触发阈值 0.60。只读取任务输入和 Blackboard，**不读取 benchmark gold 或 Evaluator 输出**。
3. 预算足够且风险过阈值时，Reviewer 在任务运行中加入。它通过白名单 `verify_passage` 核验冲突，更新 Claim，交给 Evidence Auditor 与 Synthesis。预算不足或风险低则记录跳过，不伪造参与。
4. `collaboration_decision`、`agent_joined`、`node_skipped`、工具调用、报告和成本存档；网页实时显示真实事件及团队变化。
5. `CollaborationStudy` 在 train 失败中寻找 `contradiction_missed`，只在出现该失败时生成三个阈值候选；dev 选择，原有严格 gate 检查，过关后才用独立 validation 检查；只有以当前生产版为直接父版本且 validation 过关才 PROMOTE。测试集在此流程中不可访问。

形式化地，在检索后的状态 `x` 上，`r(x)` 为预注册的风险信号最大值，角色动作 `a=1[r(x)≥τ 且剩余预算≥审稿成本]`。研究问题不是这个阈值公式本身是否复杂，而是风险条件化的角色调用能否在真实科研证据任务中产生可重复、足以抵消开销的边际效益。

## 实际运行与负结果

执行：

```powershell
.\.venv\Scripts\python.exe main.py demo --task lit --policy v0 --collaboration risk
.\.venv\Scripts\python.exe main.py collaboration-study --parent production --epoch 1
.\.venv\Scripts\python.exe main.py collaboration-study --parent v0 --epoch 1
```

2026-09-20 的教学合成记录：

- 生产父版本 `v9`：6 个 LitAudit 训练样本中没有 `contradiction_missed`；结果 `NO_CANDIDATE`，生产指针未改变。
- 研究性父版本 `v0`：6 个训练失败触发候选。3 个开发样本的主分数 `0.70 → 1.00`，未解决严重问题 `3 → 0`；但成本比 `1.3205 > 1.25`，一次实测延迟比约 `1.384 > 1.35`，故 `REJECT_DEV`，未触碰 validation/test。这不是“提升 30% 后上线”。
- 三个阈值在当前几乎同质的合成开发样本上表现相同，**不能声称学到了有效阈值**。

结果原件位于 `runtime/experiments/collaboration_study/`。每组有 `raw_results.json` 与 SHA256；每条任务有 manifest、事件、工具调用、Blackboard、报告、评价。延迟是本机实测且会随机器负载波动；成本单位是系统内抽象预算，不是人民币或真实 API 账单。

## 论文前必须解决的证据缺口

1. 当前 45 条 benchmark 是少数教学模板重复变体，**不能**用于发表性能结论。它们的输入甚至给出 passage `relation` 与 `evidence_ids`，属于标注可见的闭集实验，不能代表对未知论文的自主发现。
2. 当前 `nova/jiuwen/model_adapter.py` 的模型调用没有接入这些领域 Agent 的推理路径。`live` 目前不能被描述成“已完成真实大模型科研实验”；没有 API 凭证时状态为 `NOT_RUN_NO_CREDENTIALS`。
3. 推荐先接入 [SciFact](https://arxiv.org/abs/2004.14974) 的原始 claim／abstract／rationale，扩展到 [SciFact-Open](https://arxiv.org/abs/2210.13777) 检查开放域检索，并以 [Evidence Inference 2.0](https://aclanthology.org/2020.bionlp-1.13/) 检查跨文段推理。训练时不能把 gold evidence ID 或 relation 交给 Agent；评测端另存并冻结。下载、转换、协议与许可需单独审计。
4. 比较至少包括：最小团队、总加 Reviewer、任务前静态深队、本文风险触发、随机/预算匹配团队；做“无风险信号”“无 Reviewer 修复”“无 Auditor”“无验证门控”消融。不同模型与多个种子做成对置信区间；人工盲审一部分证据支撑关系。特别报告风险误报、漏报、严重错误、角色边际效益、token/人民币成本与延迟。
5. 若真实数据中的风险路由并未改善质量—成本前沿，论文应报告负结果或改写问题，而不是改 evaluator、窥探 test 或展示挑选过的个例。

当前阶段适合写**机制与系统原型草稿**，不适合写“已验证自演进显著优于现有方法”的投稿结论。
