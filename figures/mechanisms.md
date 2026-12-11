# 机制图图源与核查说明

## 图源

`mechanisms.py` 仅用 Python 标准库生成原生 SVG。图中每个文字、图标、路径和矩形均可单独编辑，SVG 也能在矢量编辑器中打开。需要再导出 PDF 与 PNG 时，在安装 Playwright 和 Chromium 的 Node.js 环境中运行 `node mechanisms.cjs`。可将环境变量 `BROWSER_PATH` 指向本机的 Chromium 系浏览器。导出脚本会检查文字的边界框并提示可能重叠的对象。

本次在 Windows 上用 Microsoft Edge 输出单页矢量 PDF 和不透明 PNG。图 1 和图 2 的宽度均为 2,900 像素，按论文约 146.3 毫米版心计算约 503 dpi。SVG 对中文优先使用微软雅黑，若本机缺少该字形，可使用 Noto Sans CJK SC；外发优先用已嵌入字形的 PDF 或高分辨率 PNG。颜色同时配合文字或虚线表示类别，箭头表示信息传递或动作依赖，不表示统计因果。

## 机制图与实现对应

- **Figure 1. Overview of SubmitGuard's Rule-to-Action Framework**。图中的三行规则来自不同目标，不能将它们合并成一套 PLOS ONE 规则。R1 是两场会议的匿名检查，R2 和 R3 是 PLOS 两刊的摘要与单独投稿信要求。图中 R1–R3 为排版序号，代码中对应 `ANON`、`ABSTRACT` 和 `LETTER`。请对照 `backend/guides.py` 和 `rules/*.json` 查阅原句、时间和来源。
- **Figure 2. Evidence-Guided Cross-Venue Migration**。左右对比来自 [NeurIPS 2025 征稿说明](https://neurips.cc/Conferences/2025/CallForPapers) 和 [ICLR 2026 作者指南](https://iclr.cc/Conferences/2026/AuthorGuide)。对照 [NeurIPS 样式包](https://media.neurips.cc/Conferences/NeurIPS2025/Styles.zip) 和 [ICLR 官方模版](https://github.com/ICLR/Master-Template/blob/master/iclr2026.zip)。迁移示例保留 article 文档类，更换样式包。移出表示停止检查旧规则，不删除研究材料。待定表示来源不足时的分支，图示不意味着同一案例会出现全部五类差分。
- PLOS 指南原始来源为 [PLOS ONE](https://journals.plos.org/plosone/s/submission-guidelines) 与 [PLOS Computational Biology](https://journals.plos.org/ploscompbiol/s/submission-guidelines)。页内可按 Abstract、Cover letter 和 Author Summary 查找条目。

用项目的 Python 环境运行 `python figures/mechanisms_check.py` 可离线对照图 1–3 的来源。脚本读取 `fig2_evidence.json` 中的两组实测差分、四个官网原始页面的 SHA-256、网址与抓取日期，重新运行规则编译和差分并比对结果。脚本还核对图 3 的输入样稿，不会访问网络或启动编译器。

## 编译反馈的独立调试记录

**Figure 3. Execute–Verify–Repair Loop**。使用项目公开的构造样稿 `templates/main.tex`，在 article 文档类上应用 ICLR 2026 样式并切换匿名设置。第 1 轮失败发生在处理过的工作副本第 20 行，原始文稿和工作副本的行号可能不同。公式使用了 `\text`，而导言区未加载 amsmath。第 2 轮加入该宏包后，pdfLaTeX 报告生成 1 页 PDF。图中的日志行取自 `fig3_evidence.json`，其中存有原始调试日志与输入的 SHA-256。编译器输出的文件大小只标识本次运行，跨设备、日期及 TeX 版本可能变化。

该记录属于独立调试样例，不能加进正式评测的任务分母。单次编译输出也不能证明匿名、投稿信和全部学术条款均已满足。交付阶段仍需按规则复核。

## 论文机制图研读

于 2026 年 12 月 11 日查看以下原始论文的图 1，参考信息组织方式，未复制原图或实验数据。

| 来源及图号 | 阅读观察 | 本项目的用法 |
|---|---|---|
| [Yao 等，ReAct: Synergizing Reasoning and Acting in Language Models，ICLR 2023，第 2 页图 1](https://arxiv.org/pdf/2210.03629#page=2) | 同一任务并列显示动作和环境返回，读者能判断哪次操作改变了证据 | 把执行、工具实际反馈与复检区分开，失败箭头只返回可执行步骤 |
| [Lewis 等，Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks，NeurIPS 2020，第 2 页图 1](https://arxiv.org/pdf/2005.11401#page=2) | 通过分区、堆叠文档与单向箭头表达检索和生成之间的中间表示 | 图 1 将来源、结构化规则、文件证据分区，规则卡片与对应的检查行复用编号 |
| [Schick 等，Toolformer: Language Models Can Teach Themselves to Use Tools，NeurIPS 2023，预印本第 1 页图 1](https://arxiv.org/pdf/2302.04761#page=1) | 在具体语境中并列展示工具的输入和返回值 | 以署名、词数、附件三个实际检查对象展示专业工具的职责，避免把所有判断归给语言模型 |

课程版的图号按正文出现顺序排列，图源的文件名按完整项目的图 1–5 顺序排列，两者可以不同。
