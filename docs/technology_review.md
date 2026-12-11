# SubmitGuard 技术调研

查阅日期为 2026 年 12 月 11 日。以下对照 GitHub 默认分支的实际提交、项目说明、官方文档和关键代码路径。提交号链接可定位完整版本。在线文档可能独立更新，具体实现以固定提交为准。本次做静态阅读，没有安装并逐个运行这些框架。下文的设计取舍供实现与验收对照，实际功能以本项目代码和运行日志为准。

## 选择轻量状态机的理由

投稿准备同时包含可直接计算的问题和必须由作者决定的问题。前者需要可重复的工具，后者需要能停下来的执行器。一次处理一份项目、使用少数固定动作时，显式状态、独立工作副本和有上限的重试就能表达主流程。多模型互相评价会额外引入调用成本，也无法替代 PDF 解析、源文件差分或编译退出码。

| 工程问题 | 参考机制 | 对投稿准备的设计含义 |
| --- | --- | --- |
| 状态放在哪里 | LangGraph 的线程检查点、CrewAI 的 Flow UUID | 用任务标识关联规则快照、阶段、输入摘要和当前产物。会话记录只作辅助。 |
| 工具由谁选择 | Dify 的函数调用、Deep Agents 的文件权限 | 模型在预先登记的动作中建议候选。执行前校验参数和目标文件，官网文本只作数据。 |
| 长任务怎样拆 | LangGraph 的下一步调度、n8n 的执行栈 | 先决定适用规则，再检查、修改副本、编译、复读和打包。文档类变更后旧 PDF 的验证结果失效。 |
| 怎样处理失败 | n8n 按节点限次重试、OpenHands 卡死检测 | 网络抖动可重试。相同编译错误必须改变修复条件或停止。真实声明、署名与缺少原始材料交给作者。 |
| 怎样恢复 | Dify 暂停快照、AutoGen 状态加载 | 区分查看历史、确认后继续与崩溃后断点恢复。最后一项还需要检查文件副作用是否已发生。 |
| 怎样记录结果 | OpenHands 持久事件、AutoGen 工具执行事件 | 给每次调用独立编号，关联输入、耗时、实际返回、错误以及文件差异。同一任务的重试不能覆盖首次错误。 |
| 怎样判定完成 | Browser Use 的步数和时间预算、Dify 的评估轨迹 | 预算耗尽、工具执行成功、规则核验通过分别记录。只凭新 PDF 存在，无法证明作者信息已清除。 |

## 指定项目及代码依据

### 01　DeerFlow

[bytedance/deer-flow](https://github.com/bytedance/deer-flow) · [256ed0a5a2](https://github.com/bytedance/deer-flow/commit/256ed0a5a2b5300b59e29a1230fb594e5c307909) · [README](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/README.md) · [MIT](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/LICENSE)

[架构说明](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/backend/docs/ARCHITECTURE.md)把代理运行环境、工具和沙箱放在不同层。[主代理工厂](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/backend/packages/harness/deerflow/agents/lead_agent/agent.py#L1371)为工作模式注入线程状态和中间件。[异常转换](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/backend/packages/harness/deerflow/agents/middlewares/tool_error_handling_middleware.py#L175)把工具异常封装成错误消息，保留调用关联，让后续步骤看到失败。[澄清处理](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/backend/packages/harness/deerflow/agents/middlewares/clarification_middleware.py#L429)会从混合批次中只保留澄清请求，避免等作者回复时还执行同批次的文件修改。另见[工具输出持久化边界](https://github.com/bytedance/deer-flow/blob/256ed0a5a2b5300b59e29a1230fb594e5c307909/backend/packages/harness/deerflow/agents/middlewares/TOOL_OUTPUT_PERSISTENCE.md)。适合借鉴的一点是，缺少作者资料时可以先标记待确认，不能把模型拟写的简介自动当作最终材料。

### 02　LangGraph

[langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) · [d2155000d4](https://github.com/langchain-ai/langgraph/commit/d2155000d4a94395e27d857937649e8c2ef5c6d9) · [README](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/README.md) · [MIT](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/LICENSE)

[持久化文档](https://docs.langchain.com/oss/python/langgraph/persistence)区分单线程检查点和跨线程存储。[put_writes](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/libs/langgraph/langgraph/pregel/_loop.py#L485)记录任务已提交的写入，[tick](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/libs/langgraph/langgraph/pregel/_loop.py#L672)合并可见更新并准备下一批任务，[检查点写入](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/libs/langgraph/langgraph/pregel/_loop.py#L1308)保存状态。[重试策略](https://github.com/langchain-ai/langgraph/blob/d2155000d4a94395e27d857937649e8c2ef5c6d9/libs/langgraph/langgraph/pregel/_retry.py#L658)先按异常类型匹配，再比较尝试次数并等待。恢复时应先读取已经成功的检查，避免重复调用收费接口。写入 ZIP 等外部动作还需以产物摘要判定能否复用。

### 03　Browser Use

[browser-use/browser-use](https://github.com/browser-use/browser-use) · [8e6a1c11b8](https://github.com/browser-use/browser-use/commit/8e6a1c11b8f869f066a8331f6c53975480946aee) · [README](https://github.com/browser-use/browser-use/blob/8e6a1c11b8f869f066a8331f6c53975480946aee/README.md) · [MIT](https://github.com/browser-use/browser-use/blob/8e6a1c11b8f869f066a8331f6c53975480946aee/LICENSE)

当前提交对应 1.0 系列。[参数文档](https://docs.browser-use.com/open-source/customize/agent/all-parameters)与[迁移表](https://github.com/browser-use/browser-use/blob/8e6a1c11b8f869f066a8331f6c53975480946aee/MIGRATING.md#L156)显示，旧版 pause、resume 和历史重放接口已有变化，不能直接照搬旧教程。该版本让模型在持续存在的 Python 交互环境中操作浏览器，[运行循环](https://github.com/browser-use/browser-use/blob/8e6a1c11b8f869f066a8331f6c53975480946aee/browser_use/agent/loop.py#L1373)把历史交给执行器，并区分超时、步数上限和其他错误。[兼容层](https://github.com/browser-use/browser-use/blob/8e6a1c11b8f869f066a8331f6c53975480946aee/browser_use/agent/service.py#L107)也说明单次代码执行失败可以在剩余步数内处理。对投稿指南采用范围更小的读取器即可。保存来源链接、摘录与访问时间，抓取失败时不从模型记忆补全规则。

### 04　OpenHands Agent Canvas

[OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) · [ea01744cd2](https://github.com/OpenHands/OpenHands/commit/ea01744cd2bdeddff05984f23ccca32c3bf56390) · [README](https://github.com/OpenHands/OpenHands/blob/ea01744cd2bdeddff05984f23ccca32c3bf56390/README.md) · [MIT](https://github.com/OpenHands/OpenHands/blob/ea01744cd2bdeddff05984f23ccca32c3bf56390/LICENSE)

[官方架构说明](https://github.com/OpenHands/OpenHands/blob/ea01744cd2bdeddff05984f23ccca32c3bf56390/docs/architecture.md)明确区分 React 前端和 Agent Server。[事件适配器](https://github.com/OpenHands/OpenHands/blob/ea01744cd2bdeddff05984f23ccca32c3bf56390/src/api/event-service/event-service.api.ts#L40)向指定会话发送确认响应，[历史查询](https://github.com/OpenHands/OpenHands/blob/ea01744cd2bdeddff05984f23ccca32c3bf56390/src/api/event-service/event-service.api.ts#L71)返回可分页的原始事件。分离事件流和历史读取后，页面重载时能重新获取事实。任务列表能展示上次的输出，并不意味着中断的执行已自动续跑。

### 配套执行层　OpenHands Software Agent SDK

[OpenHands/software-agent-sdk](https://github.com/OpenHands/software-agent-sdk) · [e4dbb6c3aa](https://github.com/OpenHands/software-agent-sdk/commit/e4dbb6c3aad3a985687ff777eb95c03089f17505) · [README](https://github.com/OpenHands/software-agent-sdk/blob/e4dbb6c3aad3a985687ff777eb95c03089f17505/README.md) · [MIT](https://github.com/OpenHands/software-agent-sdk/blob/e4dbb6c3aad3a985687ff777eb95c03089f17505/LICENSE)

[会话持久化文档](https://docs.openhands.dev/sdk/guides/convo-persistence)以同一标识和目录恢复会话。[EventStore.append](https://github.com/OpenHands/software-agent-sdk/blob/e4dbb6c3aad3a985687ff777eb95c03089f17505/openhands-sdk/openhands/sdk/conversation/event_store.py#L315)将事件写入文件，启动时可[扫描并重建索引](https://github.com/OpenHands/software-agent-sdk/blob/e4dbb6c3aad3a985687ff777eb95c03089f17505/openhands-sdk/openhands/sdk/conversation/event_store.py#L462)。[卡死处理](https://github.com/OpenHands/software-agent-sdk/blob/e4dbb6c3aad3a985687ff777eb95c03089f17505/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L964)在行动反复出错时给出提示并检测停滞。处理 LaTeX 时可用错误指纹和文件差分检测无效重复，界面直接展示编译器观察值。

### 05　Dify

[langgenius/dify](https://github.com/langgenius/dify) · [38fa9027c3](https://github.com/langgenius/dify/commit/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb) · [README](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/README.md) · [Dify Open Source License](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/LICENSE)

[函数调用执行器](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/api/core/agent/fc_agent_runner.py#L132)准备候选工具，在循环末轮清空可用工具，[调用记录](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/api/core/agent/fc_agent_runner.py#L341)保存调用元数据和响应。这一旧版 Agent 路径与工作流的[暂停数据恢复](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/api/core/app/layers/pause_state_persist_layer.py#L86)属于不同模块。[Human Input 文档](https://docs.dify.ai/en/use-dify/nodes/human-input)给出人工确认节点的实际交互。[评估运行器](https://github.com/langgenius/dify/blob/38fa9027c34a91a6ca539005c3ff4f0b2c72a7fb/api/core/evaluation/runners/agent_evaluation_runner.py#L29)先归一化轨迹，再把数据交给评估逻辑。适合借鉴的是将检测标签、执行记录和事后评分分别保存。仓库许可证在 Apache 2.0 基础上对多租户和前端标识另设条件，应单独审阅。

### 06　n8n

[n8n-io/n8n](https://github.com/n8n-io/n8n) · [5d77b56b60](https://github.com/n8n-io/n8n/commit/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2) · [README](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/README.md) · [Sustainable Use License 1.0 等](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/LICENSE.md)

[等待恢复](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/packages/core/src/execution-engine/workflow-execute.ts#L1564)处理 waitTill 与上次节点数据，[节点重试预算](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/packages/core/src/execution-engine/workflow-execute.ts#L1907)会约束次数和间隔，并区分恢复时已带回的错误。[执行栈](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/packages/core/src/execution-engine/workflow-execute.ts#L2062)和[错误输出](https://github.com/n8n-io/n8n/blob/5d77b56b60ceb3256f94edbc6a5528f21fbfb6e2/packages/core/src/execution-engine/workflow-execute.ts#L2161)决定下游接收什么数据。[错误处理文档](https://docs.n8n.io/flow-logic/error-handling/)还展示了独立错误工作流。投稿系统可将抓取失败导向来源待核实，将可定位的编译错误导向重新规划。许可证对企业版文件、分支与第三方组件有不同约定，不能统一按 MIT 理解。

### 07　CrewAI

[crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) · [577a09f41a](https://github.com/crewAIInc/crewAI/commit/577a09f41ae7ae922572a032ce6ecb055f992b8b) · [README](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/README.md) · [MIT](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/LICENSE)

[Flows 文档](https://docs.crewai.com/en/concepts/flows)说明顺序触发、分支与共享状态。[兼容入口](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/lib/crewai/src/crewai/flow/flow.py#L1)把装饰器、定义和运行时分开。[resume](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/lib/crewai/src/crewai/flow/runtime/__init__.py#L1374)继续待反馈流程，[方法失败事件](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/lib/crewai/src/crewai/flow/runtime/__init__.py#L3143)保留失败上下文，[SQLite 存储](https://github.com/crewAIInc/crewAI/blob/577a09f41ae7ae922572a032ce6ecb055f992b8b/lib/crewai/src/crewai/flow/persistence/sqlite.py#L219)按 Flow UUID 取回最新的状态记录。可以借用事件驱动分支，使新增附件和模板变更各自触发相关验证，避免因附件缺失反复改写正文。

### 08　Microsoft AutoGen

[microsoft/autogen](https://github.com/microsoft/autogen) · [8390985108](https://github.com/microsoft/autogen/commit/8390985108cb1e3881f5f7297765758d8ad2540c) · [README](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/README.md) · [CC BY 4.0 文档](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/LICENSE) · [MIT 代码](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/LICENSE-CODE)

[AssistantAgent 工具循环](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py#L1149)按最大工具轮数执行，[事件封装](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py#L1235)区分模型的请求和实际的执行结果，[错误路径](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py#L1621)将异常标成错误结果。模型可以继续分析结果，但反思本身不等于文件已验证。团队层通过[save_state 与 load_state](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/packages/autogen-agentchat/src/autogen_agentchat/teams/_group_chat/_base_group_chat.py#L748)分别保存成员和管理器状态，见[状态管理文档](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/state.html)。课程项目更值得保留的是明确的终止条件和请求、结果配对。

## 追加检索的高关注度项目

### 09　LangChain Deep Agents

[langchain-ai/deepagents](https://github.com/langchain-ai/deepagents) · [d0e1399064](https://github.com/langchain-ai/deepagents/commit/d0e1399064d0d201925147a238766215ab97fa1f) · [README](https://github.com/langchain-ai/deepagents/blob/d0e1399064d0d201925147a238766215ab97fa1f/README.md) · [MIT](https://github.com/langchain-ai/deepagents/blob/d0e1399064d0d201925147a238766215ab97fa1f/LICENSE)

以 agent harness、skills、memory、tool calling 为关键词检索，择取直接覆盖这些机制的项目。查询时 GitHub 仓库元数据记录 31,953 个星标，星标只用来筛选阅读对象。[官方概览](https://docs.langchain.com/oss/python/deepagents/overview)说明了其与 LangGraph 的关系。[技能加载器](https://github.com/langchain-ai/deepagents/blob/d0e1399064d0d201925147a238766215ab97fa1f/libs/deepagents/deepagents/middleware/skills.py#L3)先提供元数据，再按需读取详细指令。[图组装逻辑](https://github.com/langchain-ai/deepagents/blob/d0e1399064d0d201925147a238766215ab97fa1f/libs/deepagents/deepagents/graph.py#L967)组合文件系统、子任务和技能，[人工介入中间件](https://github.com/langchain-ai/deepagents/blob/d0e1399064d0d201925147a238766215ab97fa1f/libs/deepagents/deepagents/graph.py#L1029)可拦截需要审核的动作。将期刊规则按来源、版本和适用阶段组织有助于减少上下文。下载的指南不能被当成可信的技能脚本。

## 方法来源与适用边界

1. YAO S, ZHAO J, YU D, et al. [ReAct: Synergizing Reasoning and Acting in Language Models](https://openreview.net/pdf?id=WE_vluYUL-X)[C]//International Conference on Learning Representations. 2023. [作者项目页](https://react-lm.github.io/)给出动作和环境观察交替的例子。这里借鉴的是用工具反馈更新下一步决策的方法。
2. SCHICK T, DWIVEDI-YU J, DESSI R, et al. [Toolformer: Language Models Can Teach Themselves to Use Tools](https://proceedings.neurips.cc/paper_files/paper/2023/hash/d842425e4bf79ba039352da0f658a906-Abstract-Conference.html)[C]//Advances in Neural Information Processing Systems. 2023, 36. [DOI 10.52202/075280-2997](https://doi.org/10.52202/075280-2997). 论文讨论学习调用外部 API。使用现成模型选择投稿工具时，不能据此声称复现了其自监督训练。

这些工作支持“让工具提供外部观察、把反馈纳入下一步行动”的设计思路。投稿规则是否正确、自动修改是否安全、输出能否复编译，仍需要独立的样例与运行证据。
