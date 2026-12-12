# 架构与证据链

浏览器通过同源 FormData 建立任务。FastAPI 为每个会话生成随机 HttpOnly Cookie，SQLite 记录会话摘要和任务 JSON。每个任务使用随机目录，分为 original、working 和 out。后端单工作线程串行调用检查和编译工具，前端轮询已保存事件。完成或出错均可从任务历史读取。中断任务在服务重启后显示错误，可用原稿创建新任务，不做未完成步骤的精确断点恢复。

| 阶段 | 文件与入口 | 关键产物与边界 |
|---|---|---|
| INIT | backend/api.py、files.unpack | 文件白名单、ZIP 路径及符号链接拦截、独立原稿和工作副本。限制输入 20 MiB，解压总量 50 MiB、250 项。非支持扩展名不会随包传递，请另存原始工程 |
| RESEARCH | guides.search_venue、fetch_official_guideline | 固定官方链接目录或在线抓取。日期、散列和短摘录保留在规则快照，读取失败保留未知 |
| COMPILE_RULES | guides.snapshot、extract_submission_rules、model.plan | 英文短句匹配、数值与阶段检查。可选模型对工具编号排序，漏选项追加，模型无文件权限 |
| AUDIT | files.inspect_latex、inspect_pdf、audit | 直接图像和文献键、元数据、英文词数和必要材料。正文页数不可从总页数反推，超出时交人复核 |
| PLAN | guides.compare_rule_sets、workflow.plan_migration | 跨目标的适用条款对照、受影响文件、顺序依赖。Remove 仅表示退出当前检查 |
| EXECUTE | files.edit_latex、generate_cover_letter、generate_highlights | 允许受限导言区修改、同名图像路径修正。未核实基金、作者简介及承诺不自动生成事实。要点摘录和投稿信均为草稿 |
| VERIFY / REPLAN | files.compile_latex、analyze_compile_log、workflow.run | 读取成功或失败日志，最多三轮，已知宏包映射。重新解析 PDF，核验原始文件散列，忽略已授权插图路径后比对主稿正文 |
| DELIVER | workflow.dump、run | 各项前后证据、diff、manifest、review、报告和经完整性测试的 ZIP。ZIP 用于内部复核，禁止直接提交给匿名审稿方 |

## 接口

GET /health、GET /api/config、GET /api/sample。POST /api/intent 将任务描述传给所选云端 API，返回待确认的来源、目标、任务类型、约束、优先项、交付物和待确认事项。POST /api/tasks 接受可选 file、venue、source、mode、stage、provider、priority、paper_type、refresh 和临时 api_key。GET /api/tasks 列本会话近期任务，GET /api/tasks/{id} 返回状态和活动。POST /api/tasks/{id}/repair 从原件另开一次修复，沿用云端提供方及优先项。服务读取对应环境变量或本次提交的密钥，任务记录不保存密钥。GET /api/tasks/{id}/files/{name} 仅读取清单内文件。DELETE /api/tasks/{id} 删除已结束任务和该任务的文件，派生任务须单独删除。

## 编译边界

Windows 采用无网络能力的 AppContainer，按用户复制 TeX Live 运行所需的文件到本机缓存，临时盘符映射只在编译期存在。编译子进程得到裁剪的环境变量，禁用 shell escape，限制文件路径，单轮 24 秒。独立临时目录处理后移除。只支持本机一个服务进程。Linux Compose 设计采用独立离线编译服务，由共享工作队列传递单任务副本，禁用网络、宿主 Docker 套接字和特权。后者只通过配置解析，未验证启动。

本地服务用于可信作者的个人环境。会话隔离不能代替生产认证、资源配额与多租户隔离。不要直接暴露端口。任务会留在磁盘直到作者清理，浏览器 Cookie 过期后需手动清理失联目录。公开版本只发布 public_demo，禁用联网调用、上传和 TeX 执行。
