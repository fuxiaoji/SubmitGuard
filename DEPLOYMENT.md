# 安装、运行与部署证据

## 已上线的公开演示

[GitHub](https://github.com/fuxiaoji/SubmitGuard) 的 main 分支保存产品源代码和公开实验，gh-pages 分支仅发布 public_demo 的静态文件。[站点](https://fuxiaoji.github.io/SubmitGuard/) 已通过 HTTPS 访问。2026-12-11 使用 Edge 验证页面、样式、字体、脚本及图标均返回 200。两篇示例、四个目标、三个阶段共 24 个组合运行、下载并解析 JSON。另测了署名清除、复核和恢复原始样例，缺 PDF 时匿名验证保留 UNKNOWN。证据见 [运行记录](screenshots/public-demo-check.json)。

静态版仅在浏览器中执行示例子集。不会上传作者文件、联网提取新规则、编译源码或调用付费模型。快照变动后应先复核短摘录，运行 `python public_demo/refresh.py`，在本机重新用浏览器验证，再仅发布该目录。不要把本地数据目录或课程验收包挂到站点。

## Windows 本地完整版

1. 需要 Python 3.11+（实测 3.13.15）、Node.js 与 npm（实测 Node 24.19）、Windows TeX Live 2026。先安装 TeX Live 的 LaTeX、推荐字体、常用扩展。pdflatex 应在 PATH 中或位于 C:/texlive/年份/bin/windows。缺 TeX 时可用核验功能。浏览器端 UI 验收使用 Edge。
2. 双击 `start.bat`。首次创建 .venv 并安装 Python 依赖。缺少打包页面时，先运行 npm ci 和 npm run build。打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。[健康检查](http://127.0.0.1:8765/health) 返回 status 为 ok。依赖或前端变动后按 README 手动重新安装与构建。退出时在服务窗口按 Ctrl+C。不要在工作目录同时启动多个服务实例。
3. 初次编译需要可用的 Windows AppContainer、盘符和缓存空间。本机缓存约 426 MB，位于用户 LocalAppData 下的 SubmitGuard/tex-2026-v2。安装包更新后，可在关闭程序后清理本工具该缓存让它重新复制。源 TeX Live 不更改。首次换模板需要网络获取 [NeurIPS 样式](https://media.neurips.cc/Conferences/NeurIPS2025/Styles.zip)、[ICLR 样式](https://github.com/ICLR/Master-Template/blob/master/iclr2026.zip) 及必要的 CTAN 依赖，保存到 .local/styles。工具只使用通过固定 SHA-256 的样式和所需组件。版本变更时人工复核再更新。
4. 默认使用本地规则和已存官方摘录。在线刷新只访问四个已登记 URL。启用本地模型前，先在本机启动 Ollama，核对模型列表，必要时在 PowerShell 里设置 `$env:OLLAMA_MODEL='本机已有标签'` 再启动本项目。产品不会下载模型。实测模型是 Qwen2.5 7B Q3_K_M，Ollama 模型摘要前缀 4f8204bb28dc。可选 [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) 与 [MiniMax](https://platform.minimax.io/docs/api-reference/text-openai-api) 通过服务器端固定地址调用。仅在作者选择时发出请求，仅发送公开规则和检查编号。两项均未进行计费实测。不要把密钥写进代码或 Git。
5. 项目默认保存在 .local。任务历史菜单可按项删除已完成或失败的任务。浏览器 Cookie 用于隔离访问，7 天后可能失效。单用户机器清空历史时先停服并备份必要材料，再清理本项目的数据目录。没有企业级账号、长期自动清理或多人访问保障。

## Docker Compose 验证边界

```sh
docker compose config --quiet
docker compose up --build
# 在另一个终端运行
python tests/compose_smoke.py
docker compose down
```

Compose 默认 SG_PUBLIC=1，仅开放内置稿件、快照与确定性工具，端口只映射到回环地址。app 和 compiler 分开构建，compiler 使用非 root 用户和独立临时文件系统，network_mode 为 none，禁用全部 Linux capabilities。共享卷仅用于依次交接编译任务。data 卷保存 SQLite 与任务文件。只有可信的个人环境才考虑将 SG_PUBLIC 设为 0。当前 Compose 不转发宿主机 Ollama。正式运行前须验证导入、编译隔离、删除和资源限制。

- 本机无 Docker CLI/Engine，原生 `docker compose up --build` 无法找到命令。另从 [Docker 官方发布](https://github.com/docker/compose/releases/tag/v5.8.1) 取得 Windows 独立 Compose 5.8.1 并按官方 API 摘要校验。执行 `docker-compose config --quiet` 退出码 0。继续执行 `docker-compose up --build --detach` 时找不到 docker_engine 命名管道，镜像构建、容器启动和跨容器任务未获验证。
- 尝试使用现有 GitHub 凭证创建公开 Linux CI 实测，服务器拒绝写入 workflow，该凭证缺少 workflow 范围。未扩大权限。可供授权运行环境使用的模板保留在 deployment/compose-ci.yml，当前未启用。详细错误见 [验证日志](deployment/validation.txt)。
- 本次在 Windows 原生服务上另通过同一份 tests/compose_smoke.py 的 HTTP 冒烟测试，包括健康状态、首页、ICLR 失败重试、打包下载和删除。这验证了 HTTP 行为，不能替代容器验证。
