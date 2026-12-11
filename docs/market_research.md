# 投稿准备的用户需求与竞品证据

查阅日期为 2026 年 12 月 11 日。核对对象包括 8 个商业产品或出版商系统、2 个专用工具和 2 个智能体技能。全表见同目录的 `competitor_comparison.csv`。每行列出 11 项能力、适用条件和原始来源。这里依据厂商说明、帮助页、公开仓库和已发表研究，没有注册付费功能，也没有把产品说明当作独立实测。

## 作者在哪些环节花费时间

一份手稿在投稿前常有几种需要同步的版本。源文件中删去了作者，导出的 PDF 可能仍带作者元数据。编辑要求单独上传的材料，即使在主稿里出现，也未必已放进交付目录。转投还要区分哪些差异只影响排版，哪些必须由作者重新确认。这三类情形分别适合做交叉核验、文件清点和规则差分。

LeBlanc 等的[国际横截面调查](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0223116)纳入来自 41 个国家的 372 名受访者。每篇稿件的格式处理时间中位数为 14 小时，统计范围从初次投稿延续到录用且具备出版条件。该调查采用滚雪球抽样，回顾的是 2017 年的经历，约六成受访者来自加拿大。这个数字能说明排版负担，不能直接估算中国学生的支付意愿、当前市场规模或 SubmitGuard 的节时效果。

出版商流程也能说明问题发生在哪里。[Springer Nature 的投稿说明](https://www.springernature.com/gp/snapp/submitting/how-to-submit)将上传主稿、投稿信、作者信息确认和提交后技术检查列为不同环节。源文件能编译成功，只回答了其中一个问题。[ACL pubcheck 的使用提醒](https://github.com/acl-org/aclpubcheck/blob/fb584f3de4b0c1d68b6e02f961e896c12440644b/README.md)指出，匿名审稿稿件中的行号可能引起边距误报。选错投稿阶段会让有效的检查工具得出误导性的结论。

## 典型用户及任务

| 谁在做决定 | 触发场景 | 可观察的价值 | 最需要避免的代价 |
| --- | --- | --- | --- |
| 首次投稿的学生 | 投稿前逐项核对要求 | 从规则原文定位到文稿页、源文件行或缺失文件 | 把未查到的要求误判为合规 |
| 研究生和通讯作者 | 收到技术退回或编辑要求补件 | 看清哪些项已修复、哪些需本人作答 | 让自动生成的声明代表作者承诺 |
| 转投作者 | 改投另一期刊或会议 | 查看模板及附件变化，复核修改范围 | 研究数据、公式、作者顺序被连带改动 |
| 课题组负责人 | 为不同成员重复核对同一来源 | 复用有日期的规则记录并检查变动 | 未公开工程被错误共享或上传 |

以上是业务假设。本轮调研没有访谈样本、真实转化率、收入、退稿率变化或人工耗时对照。

## 最接近的方案

| 方案 | 公开资料已说明的能力 | 对比较结论的约束 |
| --- | --- | --- |
| [Paperpal Preflight](https://paperpal.com/preflight-for-authors) | 按期刊设置检查结构、元数据、图表和声明，另有语言修订 | 不能把现有预检工具归为单纯润色。运行时是否读取最新版官网仍未知。 |
| [Overleaf MCP](https://www.overleaf.com/for/overleaf-mcp) | 获授权的外部智能体能编辑自有项目、读取编译结果并修错 | 代码修复已有直接先例。需要核对的是每个修改能否追溯到投稿条款。 |
| [SciFlow](https://support.sciflow.net/en/articles/15359432-selecting-the-right-template) | 对已有文档切换输出模板并保留内容 | 换模板已有成熟实现。是否随之检查独立附件、阶段条件和规则来源仍未知。 |
| [Journal Resubmission](https://github.com/Huihui0112/journal-resubmission/blob/90ac97118c76521e26d8741f88b734c09cae238a/SKILL.md) | 明确要求查官网、评估匿名与篇幅、转换模板、编译检查和汇总材料 | 与本项目概念重叠最多。公开技能定义可阅读，执行结果取决于运行它的智能体和工具。 |

**产品判断。** 语言修改、期刊检查、模板切换和编译纠错都已有可参照的方案。SubmitGuard 的可检验目标是让作者从一条目标场所规则出发，看到原始依据、适用条件、命中的文件、执行差异和复查结果。验收时应抽样逆向核对，从输出包回到具体日志，再回到输入文件与规则。任一环节缺证据，就在报告中保留未知或待确认。现有资料不足以支持全球首创或全面领先的论断。

## 各产品的证据范围

- **P01　Paperpal Preflight**　[技术检查说明](https://paperpal.com/blog/news-updates/product-updates/manuscript-submission-check)列出字数、文内引图、图注及声明。检查正文是否出现声明和判断 ZIP 是否漏交独立文件是两个测试。[产品页](https://paperpal.com/preflight-for-authors)还明确区分自动模块与人工投稿支持。
- **P02　Writefull**　[Revise 指南](https://help.writefull.com/writefull-revise--user-guide)说明可下载带修订痕迹的文件。[Overleaf 插件指南](https://help.writefull.com/writefull-for-overleaf--user-guide)介绍语言建议及 LaTeX 辅助。由作者采纳一条建议，不能据此确认项目能自主编译和返修。
- **P03　SciSpace**　[改写帮助页](https://scispace.com/help/en/articles/11060059-how-to-use-the-paraphraser-tool-in-scispace)说明学术表达调整功能。[较早的官方说明](https://scispace.com/resources/research-writing-simplified/)描述期刊间重新排版，保留为历史证据，当前账户与模板范围需重新实测。
- **P04　Overleaf**　[AI 功能页](https://www.overleaf.com/about/ai-features)涉及语言反馈。[编译文档](https://docs.overleaf.com/getting-started/recompiling-your-project)说明自动编译。[Error Assist](https://docs.overleaf.com/integrations-and-add-ons/ai-features/error-assist)需要用户应用建议，随后自动复编译。[MCP 接口](https://www.overleaf.com/for/overleaf-mcp)可让外部智能体操作获授权的自有项目。[生成文件说明](https://docs.overleaf.com/navigating-in-the-editor/generated-files)确认能导出含源文件和生成物的 arXiv ZIP。
- **P05　Editage**　[转投服务](https://www.editage.com/services/other/resubmission-support)由专家依据新期刊要求复查、排版并准备新的投稿信。[英语编辑](https://www.editage.com/services/english-editing)属于人工编辑服务。服务交付不能直接计为软件自动化。
- **P06　Enago**　[返修与拒稿后编辑](https://www.enago.com/publication-support-services/research-paper-revision/)和[合作服务页](https://www.enago.com/scientifyresearch/content.htm)说明换刊排版、编辑、回复信与投稿信服务。首个链接的检索索引能显示相关条款，直接打开时返回错误，保留第二条公开证据供交叉核实。
- **P07　SciFlow**　[模板帮助文档](https://support.sciflow.net/en/articles/15359432-selecting-the-right-template)说明切换模板的步骤和访问权限限制。[机构产品页](https://www.sciflow.net/en/kit/start)介绍 LanguageTool 检查，不能推定所有账户都具有相同权限。
- **P08　Springer Nature Snapp**　[作者流程](https://www.springernature.com/gp/snapp/submitting/how-to-submit)说明上传 LaTeX ZIP 后自动编译 PDF。[编辑端说明](https://www.springernature.com/gp/snapp/editing/research-integrity)确认系统以自动化支持稿件完整性、伦理与同意声明检查。部分检查发生在正式提交后。
- **P09　arXiv LaTeX Cleaner**　[项目说明](https://github.com/google-research/arxiv-latex-cleaner/blob/82d0a00a6e38828b944eae5a2cf0d3d85bef566d/README.md)列出注释、未用资源、辅助文件清理及可选图像转换。输出为待压缩目录，不据此判定具备跨期刊规则判断能力。[google-research/arxiv-latex-cleaner @ 82d0a00a6e](https://github.com/google-research/arxiv-latex-cleaner/tree/82d0a00a6e38828b944eae5a2cf0d3d85bef566d)，Apache-2.0。
- **P10　ACL pubcheck**　[项目说明](https://github.com/acl-org/aclpubcheck/blob/fb584f3de4b0c1d68b6e02f961e896c12440644b/README.md)列出字体、作者格式、边距等检测项。输出 JSON 和边距异常标注页，提供局部证据。[acl-org/aclpubcheck @ fb584f3de4](https://github.com/acl-org/aclpubcheck/tree/fb584f3de4b0c1d68b6e02f961e896c12440644b)，MIT。
- **P11　Journal Resubmission**　[技能定义](https://github.com/Huihui0112/journal-resubmission/blob/90ac97118c76521e26d8741f88b734c09cae238a/SKILL.md)要求查询官网、冲突提示、确认后迁移、输出作者检查表和变更记录。其工作流还包含有条件的文献替换，SubmitGuard 应保留原研究文献并把任何内容变更交给作者。[Huihui0112/journal-resubmission @ 90ac97118c](https://github.com/Huihui0112/journal-resubmission/tree/90ac97118c76521e26d8741f88b734c09cae238a)，仓库元数据未识别许可证，仅作行为对照。
- **P12　Paper Revision Skill**　[项目说明](https://github.com/lachlanchen/paper-revision-skill/blob/e689b4285c86d56d1bd92fa3e38c81d4126f5890/README.md)列出了计划审批、源码执行、构建、红线稿和审稿回复核验，适合参照其人工确认时机。[lachlanchen/paper-revision-skill @ e689b4285c](https://github.com/lachlanchen/paper-revision-skill/tree/e689b4285c86d56d1bd92fa3e38c81d4126f5890)，仓库元数据未识别许可证，仅作行为对照。

## 如何读能力矩阵

“支持”表示一手资料明确描述该功能。“有条件”注明适用的平台、账户或外部工具。“人工”表示专家服务。“历史”表示旧版官方材料。“流程要求”表示可读的智能体指令明确要求执行，但本轮没有独立运行。“局部”只覆盖该格注明的子环节。“未知”表示所查资料不能证实完整能力。不能将未知改写成不支持，也不宜把这些标签简单相加排名。

格式检查要求能找出问题，自动排版按模板转换单独记录。动态检索要求运行时查询官方来源，事先由期刊配置检查表不能直接满足该定义。联合核验需要对照实际源码和成稿，自动编译本身不能证明二者已核对。完整可追溯性要求能从条款追到具体文件证据及复核结果，单独的批注、日志或修订记录只计局部。

## 收费假设与下一步验证

| 方案 | 面向的需求 | 需要验证的判断 |
| --- | --- | --- |
| Free | 偶发投稿的学生先做基础核查和有限示例任务 | 能否看懂一条失败依据并独立修正 |
| Pro 按次 | 低频但赶截稿期的作者 | 自动修复 19 元一次、迁移 49 元一次能否覆盖模型、编译和支持成本 |
| Pro 订阅 | 集中返修、同时处理多篇的作者 | 39 元每月的选择率和续订率是否优于按次服务 |
| Lab | 多人共享期刊规则及批量任务的课题组 | 预算由谁审批、是否需要本地部署以及愿意支付的授权费用 |

以上均为拟议方案，未上线收费。投稿具有明显的事件触发特征。验证时可在同一批经许可的工程上交叉安排手工核查与工具辅助，分别记录作者实际操作用时、必须返工的次数、误报、漏报和接受的修订。计时应把系统等待和人工阅读分开。只有在用户愿意继续使用且每次重试的边际成本可控时，才有理由进一步测试价格。

### 需求研究原始文献

LEBLANC A G, BARNES J D, SAUNDERS T J, et al. [Scientific sinkhole: The pernicious price of formatting](https://doi.org/10.1371/journal.pone.0223116)[J]. PLoS ONE, 2019, 14(9): e0223116.
