<p align="center"><img src="frontend/public/mark.svg" alt="SubmitGuard" width="54"></p>

# SubmitGuard

**An Autonomous Agent for Academic Submission Preparation and Cross-Venue Migration**

把英文投稿条款、稿件中的证据和修改后的结果放在同一份报告里。适用于检查匿名字段、核对摘要和附件、修复受支持的 LaTeX 依赖，以及在两个会议样式之间迁移。稿件由作者最终确认，系统不会代为投稿。

[打开公开演示](https://fuxiaoji.github.io/SubmitGuard/) · [安装和部署](DEPLOYMENT.md) · [实现](ARCHITECTURE.md) · [实验与局限](experiments/failure_analysis.md) · [竞品证据](docs/market_research.md)

![实际工作台，显示官方指南、文件证据和执行记录](screenshots/02-evidence.png)

## 两种使用方式

| 能力 | GitHub Pages 演示 | Windows 本地版 |
|---|---|---|
| 输入 | 两份公开构造样稿 | ZIP、UTF-8 TeX、PDF 或自带示例 |
| 投稿条款 | 读取有日期的官方摘录 | 摘录或手动开启官网在线刷新 |
| 执行 | 浏览器核验、示例署名清理、下载 JSON | 规则和可选模型规划、独立副本修改、隔离编译、复核及 ZIP |
| 模型与隐私 | 浏览器内处理示例 | 默认 DeepSeek 云端 API。描述文字与公开指南、工具编号按需发给模型，论文文件在工作站处理 |

## Quick Start

Windows 需要 Python 3.11+、Node.js 22.12+ 和 npm。需要编译时还要安装 TeX Live，建议使用实测的 2026 版。解压后双击 `start.bat`，或在项目根目录运行以下命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8765
```

打开 [本地工作台](http://127.0.0.1:8765/)，从 Try Demo 进入。先对 NeurIPS 2025 进行初投稿核验，再选择自动修复。在文件差异中核对匿名字段与新增宏包，下载修复后的 main.tex。新建迁移任务，上传该文件，选 NeurIPS 2025 为来源、ICLR 2026 为目标。交付页中的 ZIP 是内部复核包，可能保留原始身份差异、草稿和日志，**不能整包上传匿名投稿系统**。

## 支持的官方指南

- [NeurIPS 2025](https://neurips.cc/Conferences/2025/CallForPapers) 和 [ICLR 2026](https://iclr.cc/Conferences/2026/AuthorGuide) 的指定届次主会条款。支持 article 主文件中两款官方样式包的切换、匿名检查、保守页数判断和部分声明提醒。
- [PLOS ONE](https://journals.plos.org/plosone/s/submission-guidelines) 和 [PLOS Computational Biology](https://journals.plos.org/ploscompbiol/s/submission-guidelines) 的部分摘要、署名、投稿信及作者摘要条款。规则覆盖范围见 [四份快照](rules/)，不代表其他届次或全部稿件类型。

## 工作机制

![Rule-to-Action](figures/fig1_rule_to_action.png)

1. DRC 在已支持的英文句式中提取适用条件和参数。找不到条款、参数冲突或来源不可用时保留未知。
2. ELAG 按规则编号保存原文、文件证据、工具、操作以及前后状态。模型排序不改变限值或判定标准。
3. VenueDiff 比较当前与目标的规则，区分保留、增加、移出、修改和未知。迁移只处理可安全变更的部分。
4. EVR 根据真实日志补入已知依赖，最多编译三轮，成功后重新打开 PDF。成功仅说明生成了可读 PDF，书签、引文和目录仍需定稿复核。

![真实源文件差异与日志](screenshots/03-tools.png)

## 模型设置

工作台默认调用 DeepSeek 的 `deepseek-flash`。启动前可在服务进程中配置 `DEEPSEEK_API_KEY`，也可在运行设置中临时填写密钥。另支持 MiniMax 和纯规则模式。自然语言描述发往所选云端 API，服务返回可核对的任务参数。确认后，同一服务根据公开指南和候选工具安排核验顺序。解析失败可重新输入，排序失败时按预设顺序检查。API 调用可能计费，密钥不会写入任务历史。

[DeepSeek API 文档](https://api-docs.deepseek.com/zh-cn/)

## 实测

以下为切换云端前的历史实验。三组均采用 Qwen2.5 7B，1 篇基础样稿，29 份不同输入，30 个目标，90 条记录。达标数按每项任务的预设目标统计。

| 方法 | 微平均 F1 | 检查达标 | 修复达标 | 迁移达标 | 生成可读 PDF | 秒/任务 |
|---|---:|---:|---:|---:|---:|---:|
| 普通模型 | 0.410 | 0/10 | 不适用 | 不适用 | 不适用 | 1.497 |
| 单轮工具 | 0.985 | 9/10 | 5/10 | 6/10 | 12/20 | 2.238 |
| SubmitGuard | 0.985 | 9/10 | 9/10 | 9/10 | 19/20 | 2.489 |

![实验结果，按分组与相应分母比较](figures/fig5_performance.png)

两工具组的初检相同，差异来自反馈重试。正文中的叙述性身份、缺失原图和需要实质性改写的超长摘要仍未解决。查看[计分定义](experiments/failure_analysis.md)、[原始日志](experiments/raw_results.jsonl)和[结果 CSV](experiments/results.csv)。

## 目录与复现

- `frontend/` 为 React 工作台，`backend/` 为 FastAPI、规则编译、工具与状态机，`public_demo/` 为独立浏览器版。
- `rules/` 保存来源，`templates/` 放公开示例，`figures/` 包含可编辑机制图，`experiments/` 保存用例、日志和评分脚本。
- `tests/` 包括后端回归、实验核对与浏览器脚本。安装 `tests/requirements.txt` 后运行 `python -m pytest tests/test_core.py -q` 以及 `python tests/verify_experiment.py`。
- Compose 使用单独的断网编译进程。配置通过验证，Docker 引擎启动尚未实测。参阅[部署记录](DEPLOYMENT.md)。

## Roadmap 与许可

优先验证多文件 LaTeX、文献处理与引用收敛、自然语言身份线索和更完整的人工标注集。后续再评估实验室复用规则和按次服务的需求。当前仅作公开研究展示，未选择通用开源授权，详见 [LICENSE](LICENSE)。第三方字体、软件及会议模板依原始许可使用。
