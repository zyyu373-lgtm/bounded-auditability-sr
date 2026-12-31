# 补充材料 v0.5.1

摘要层基线产生 10 个警报格，涉及 6 份报告、5 个试验键。候选臂模式保留 4 格，144 个治疗格均未定。补入 S46 全文后，要求独立单药臂时有 10 格警报，允许任一患者实际使用时有 11 格，两者均涉及 6 份报告、5 个试验键。

根目录执行 `python -X utf8 -B supplement/v05/check.py`。仅依赖 Python 3.10 以上标准库，本次实测 Python 3.13.17。检查程序只在临时副本再生。v04 保持历史计算状态，旧检查器依赖当时的正文快照，不是本公开版本的验证入口；请运行上述 v05 检查程序。原代码、数据、审计报告目录用于追溯，旧标签不作为当前结论。

## 复查路径

|文件（v05 下）|用途|
|---|---|
|手册.md、inputs.py|手工裁定、v04 事实与清单导入、Gu 全文增补、六条方案对照和版本映射。|
|facts.json、links.json|全量事实和历史查阅位置。Gu 的三组人数按化疗、免疫、靶向排列。links 中 abstract 表示历史查阅，不能作为撤证后的活动前提。|
|engine.py、各模式 JSON|active 保存当前可用的来源。grid 中 state 为四态之一，reason 为判定说明，paths 只列当前相关依据或范围外线索，witnesses 为实际触发见证，grade 只用于 T。以同一文件的 active 解析路径。|
|verify.py|不导入生成器。独立指定报告和规则成员清单，核对每一坐标、状态、作用域、证据和等级。冻结事实和新增裁定按规范化内容的 SHA-256 摘要固定。修改来源后需要重新审核预期，不能自动更新校验常量。|
|probes.py、probes.json|43 项记录，含合成、撤证、逆序和共享错误等。撤证实验核对全部状态及所列关键字段，未对任意修改后的数据库提供通用认证。|
|holdout.py、holdout.json|固定判格程序后另编的六项组合对照。校验固定程序的文本摘要，独立列出预期见证、等级和全部状态差异。同一修订者可见现有结果，不是盲验。|
|source_test.py、source_test.json|按 PMID 全库撤证，比较两事实撤回，另测五种合成候选支持。|
|report.py、summary.json、changes.json|各情景的格、报告及试验键集合与差集。triple 顺序为警报格、报告、试验键，counts 为 T、F、U、NA。old 和 oldarm 从 v0.3 历史表重建。|
|reasons.json、clusters.json|候选治疗格原因及 43 键与 42 依赖簇敏感性，差值单位为百分点。|
|results.md、parts.json|自动生成的摘要结果及正文表 2、3、4。检查正文和两份说明是否与输出一致。|
|check.py|重新导入历史数据，核验全部 13 种新设定，逐项比对派生物，另测试旧摘要和两种生成故障。|

例如查看 any.json 的 grid 中 S46/T3，沿 witnesses 读取两个单药事实的 active 条目。对比 pure.json 的同一位置，再查 probes.json 中各次撤证。S46/P4 的反证见表 1 的基因状态。按报告级判读，不把基线使用者直接分配给手术集。六个异臂证据在 results.md，候选组依据在 links.json 和各报告的 candidate。实际分析时点仍未逐图核定。

**解释范围**　旧版 other.json 及 drop.json 保留扩展案例逐格记录和删列结果。旧 ev 为历史编码，部分原因来自旧备注的粗分类，不能认定均已查原文。新网格无实证 NA。程序独立于生产判格逻辑，测试设计者与修订者相同。未做独立人类复编。

[综述 Results](https://jamanetwork.com/journals/jamaoncology/fullarticle/2816789) · [Gu 原刊第 3–4 页](https://public-pages-files-2025.frontiersin.org/journals/immunology/articles/10.3389/fimmu.2022.938269/pdf#page=3) · [S22 原摘要](https://pubmed.ncbi.nlm.nih.gov/26275735/)
