# 工具模块（Tools）Spec

## 背景
当前 RAG 系统的检索、入库等功能散落在 StoreManager 等模块中，没有统一的调用接口。后续的 ReAct 推理框架、MCP 接入、Web UI 都需要调用这些功能，需要设计一套独立的工具模块，定义统一接口，让上层随便组装。

## 目标
- 定义统一的工具接口（BaseTool），包含 name、description、parameters、execute
- 实现工具注册中心（ToolRegistry），支持注册、获取、列出、导出 function calling 格式
- 内置三个工具：knowledge_query、knowledge_save、web_search
- 工具调用时在终端显示执行信息（调用中、成功、失败）
- 工具模块独立，不依赖 ReAct、LLM 等上层模块

## 功能需求

### F1: 工具抽象基类
定义统一接口，包含：
- `name`：工具名（字符串）
- `description`：工具描述（给 LLM 看的）
- `parameters`：参数 schema（JSON Schema 格式）
- `execute(kwargs) -> ToolResult`：执行方法

### F2: ToolResult 数据结构
包含：
- `success`：bool，执行是否成功
- `output`：str，工具返回的文本
- `error`：str | None，失败时的错误信息
- `metadata`：dict，附加信息（如来源 URL、文件名等）
- `elapsed`：float，执行耗时（秒），由 BaseTool 自动计时

### F3: 工具注册中心
维护工具池，支持：
- `register(tool)`：注册工具
- `get(name)`：按名获取工具
- `list_tools()`：列出所有工具
- `to_function_schema()`：导出为 OpenAI 兼容的 tools 数组格式

### F4: KnowledgeQueryTool
封装现有 RAG 检索：
- 参数：`question: str`、`top_k: int = 5`
- 执行时调用 StoreManager.query()
- 返回拼接好的参考资料文本 + 来源列表

### F5: KnowledgeSaveTool
将文本内容写入知识库：
- 参数：`content: str`、`filename: str`、`source: str = "manual"`
- 执行时调用 StoreManager.ingest_text()（新增方法）
- 入库时自动分块、embedding、写入 FAISS + BM25 双索引
- 元数据中 filepath 设为 `__auto_saved__/{filename}`

### F6: WebSearchTool
接入 Tavily API：
- 参数：`query: str`、`max_results: int = 5`
- 执行时调 Tavily Search API
- 返回结构化结果（title + url + snippet 拼接）
- API key 从 config.yaml 的 `tavily.api_key` 读取

### F7: 搜索结果 Reranker 过滤
WebSearchTool 内置可选的 Reranker 过滤步骤：
- 搜索结果回来后过 Cross-Encoder 打分
- 过滤掉相关度低于阈值的垃圾结果
- 阈值从 config.yaml 的 `tools.rerank_threshold` 读取，默认 0.3

### F8: 工具调用显示
工具执行时在终端用 dim 样式打印调用信息：
- 调用中：`  ⚙ knowledge_query(question="Redis数据类型")`
- 成功：`  ✓ knowledge_query  1.2s`
- 失败：`  ✗ knowledge_query  0.3s  Connection timeout`
- 用 rich 的 dim 颜色不抢视觉焦点
- 时间精确到小数点后一位

### F9: StoreManager 新增 ingest_text() 方法
接收纯文本字符串而非文件路径：
- 内部手动分块 → embedding → 写入双索引
- 元数据中 filepath 设为 `__auto_saved__/{filename}`
- 与手动导入的文档区分

## 非功能需求

### N1: 独立性
工具模块不依赖 ReAct、LLM 等上层模块，可独立 import 和使用。

### N2: 可扩展性
新增工具只需继承 BaseTool 并注册到 ToolRegistry，无需修改现有代码。

### N3: 错误处理
工具执行失败时返回 ToolResult(success=False, error=...)，不抛异常。

### N4: 可配置性
Reranker 阈值、web_search 开关等参数可通过 config.yaml 配置。

## 不做的事
- ReAct 推理框架
- MCP Server 接入
- 工具权限控制
- 工具调用日志审计
- 回答质量自动评估

## 验收标准

### AC1: 工具注册
- ToolRegistry.list_tools() 返回 3 个工具（knowledge_query、knowledge_save、web_search）
- to_function_schema() 输出符合 OpenAI tools 格式的 JSON

### AC2: KnowledgeQueryTool
- 执行 execute(question="Redis 有哪几种数据类型") 返回包含参考资料文本和来源的结果
- success=True

### AC3: KnowledgeSaveTool
- 执行 execute(content="Python 3.13 新增了...", filename="python313.md", source="web_search") 成功入库
- 再用 KnowledgeQueryTool 查询能检索到刚写入的内容

### AC4: WebSearchTool
- 执行 execute(query="Python 3.13 新特性") 返回搜索结果
- API key 未配置时返回明确错误信息而非崩溃

### AC5: Reranker 过滤
- 搜索一个模糊问题，验证返回结果数量 <= max_results
- 每条结果的 score >= 阈值

### AC6: 工具独立性
- 单独 import src.tools.registry 不触发 ReAct 或 LLM 相关的 import
- 工具层无上层依赖

### AC7: 工具调用显示
- 调用时显示 `  ⚙ tool_name(...)`
- 成功显示 `  ✓ tool_name  X.Xs`
- 失败显示 `  ✗ tool_name  X.Xs  error_msg`
