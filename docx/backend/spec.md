# RAG Backend API Spec

## 背景

当前 RAG 项目已有完整的 ReAct 推理引擎（`ReActEngine`）、工具注册中心（`ToolRegistry`）、向量存储管理（`StoreManager`）和 CLI 交互界面（`REPL`）。所有功能通过命令行交互，无 HTTP API 接口。

本次目标是为 RAG 系统添加 FastAPI 后端 API 层，将现有能力通过 HTTP 暴露出去，支持前端通过 SSE 接收流式回答，并提供元数据接口让前端能动态渲染 UI。

## 目标

- 提供 SSE 流式 Chat 接口，前端实时接收 LLM 回答和工具调用过程
- 提供元数据接口（指令、快捷键、动作），支持前端动态渲染
- 提供文件管理和状态查询接口
- 保持与现有 ReAct 引擎的松耦合，不修改核心推理逻辑
- 支持 CORS 跨域，便于前端开发

## 功能需求

### F1: Chat 端点
提供 `POST /api/v1/chat` 接口，接收用户问题和可选的对话历史，调用 ReActEngine 生成回答，通过 SSE 流式推送事件。

事件类型：
- `thought`：LLM 思考过程（可配置是否推送）
- `tool_call`：开始调用工具，携带 `tool_name` 和 `params`
- `tool_result`：工具返回结果，携带 `tool_name`、`success` 和 `elapsed`
- `answer`：最终回答片段
- `error`：错误信息
- `done`：结束标记

### F2: 指令列表接口
提供 `GET /api/v1/commands` 接口，返回所有 REPL 命令的名称、描述和参数定义，供前端实现输入提示。

### F3: 快捷键配置接口
提供 `GET /api/v1/shortcuts` 接口，返回可绑定的快捷键列表及其功能描述，供前端注册键盘监听。

### F4: 动作列表接口
提供 `GET /api/v1/actions` 接口，返回可用的按钮动作列表，每个动作包含 id、标签、图标和触发的端点。

### F5: 文件入库端点
提供 `POST /api/v1/ingest` 接口，接收文件上传或目录路径，调用 StoreManager 执行入库，通过 SSE 流式推送进度。

进度事件类型：
- `parsing`：正在解析文件
- `chunking`：正在分块
- `embedding`：正在向量化
- `storing`：正在存储
- `progress`：进度更新（当前步骤/总步骤）
- `done`：完成
- `error`：错误

### F6: 状态查询端点
提供 `GET /api/v1/stats` 接口，返回已入库文件数、总块数、Embedding 提供者等统计信息。

### F7: 文件列表端点
提供 `GET /api/v1/files` 接口，返回已入库文件的列表，供前端展示。

### F8: CORS 配置
支持前端开发时的 localhost 跨域访问，允许配置白名单。

### F9: ReAct 引擎适配器
新建适配器模块，将 ReActEngine.run() 的 yield chunk 解析为结构化 SSE 事件，区分 thought/tool_call/tool_result/answer/error 五种类型。

## 非功能需求

### N1: 流式性能
SSE 连接建立后，每个事件应在 100ms 内推送给前端，避免明显延迟。

### N2: 错误处理
所有接口统一返回 JSON 结构化错误：`{"error": "message", "code": "ERROR_CODE"}`。SSE 连接中的错误通过 error 事件推送。

### N3: 配置可管理
API 相关配置（host、port、cors_origins）集中在 config/default.yaml 的 api 段，支持环境变量覆盖。

### N4: 启动方式
支持两种启动方式：
- `python -m src.api`
- `uvicorn src.api.app:app`

## 不做的事

- **不做前端页面**：只提供 API，前端单独开发
- **不做用户认证**：所有接口无需认证，后续可添加
- **不做 WebSocket 双向通信**：只用 SSE 单向推送
- **不做文件拖拽上传**：只支持路径传入或简单文件上传
- **不做对话持久化到数据库**：对话历史仅在内存中保存
- **不做批量并发入库**：一次只处理一个入库请求

## 验收标准

### AC1: Chat SSE 流式响应
调用 `POST /api/v1/chat`，能收到 SSE 事件流，事件格式为 `data: {"type":"...","content":"..."}\n\n`，结束时收到 `data: [DONE]\n\n`。

### AC2: 工具调用事件解析
当 ReAct 引擎调用工具时，SSE 事件中能正确区分 `tool_call` 和 `tool_result` 类型，包含工具名称、参数和执行结果。

### AC3: Thought 可配置
通过请求参数控制是否推送 `thought` 事件，默认不推送。

### AC4: 元数据接口可用
`GET /api/v1/commands`、`GET /api/v1/shortcuts`、`GET /api/v1/actions` 三个接口返回正确的 JSON 数据。

### AC5: 文件入库进度推送
调用 `POST /api/v1/ingest`，能通过 SSE 收到实时入库进度，包括当前步骤和完成状态。

### AC6: 状态和文件列表
`GET /api/v1/stats` 和 `GET /api/v1/files` 返回正确的统计信息和文件列表。

### AC7: CORS 跨域
前端页面能正常调用 API，无跨域错误。

### AC8: 错误处理
接口调用失败时返回结构化错误 JSON，SSE 连接中断时返回 error 事件。
