# RAG Backend API Plan

## 架构概览

```
src/api/
├── __init__.py          — 模块初始化
├── __main__.py          — 启动入口（python -m src.api）
├── app.py               — FastAPI 应用实例、CORS、路由注册
├── engine_adapter.py    — ReAct 引擎适配器（chunk → SSE 事件）
├── models.py            — Pydantic 数据模型（请求/响应）
├── routes/
│   ├── __init__.py
│   ├── chat.py          — POST /api/v1/chat
│   ├── ingest.py        — POST /api/v1/ingest
│   ├── metadata.py      — GET /api/v1/commands, shortcuts, actions
│   └── status.py        — GET /api/v1/stats, files
└── config.py            — API 配置（从 config/loader.py 读取）
```

**核心组件：**
- **app.py**：FastAPI 应用入口，配置 CORS，注册路由
- **engine_adapter.py**：将 ReActEngine 的 yield chunk 解析为结构化 SSE 事件
- **routes/**：按功能划分的路由模块
- **models.py**：Pydantic 模型定义请求体和响应体

## 核心数据结构

### SSEEvent
```python
@dataclass
class SSEEvent:
    """SSE 事件"""
    type: str           # thought | tool_call | tool_result | answer | error | done
    content: str        # 事件内容
    tool_name: str | None = None    # 工具名称（tool_call/tool_result）
    params: dict | None = None      # 工具参数（tool_call）
    success: bool | None = None     # 工具执行是否成功（tool_result）
    elapsed: float | None = None    # 工具执行耗时（tool_result）
```

### ChatRequest
```python
class ChatRequest(BaseModel):
    """Chat 请求"""
    question: str
    history: list[ChatMessage] | None = None
    show_thought: bool = False  # 是否推送 thought 事件
```

### IngestRequest
```python
class IngestRequest(BaseModel):
    """入库请求"""
    dirpath: str | None = None      # 目录路径
    file_content: str | None = None  # 文件内容（Base64）
    filename: str | None = None      # 文件名
    pattern: str = "*.docx|*.pdf"    # 文件匹配模式
```

### CommandInfo
```python
class CommandInfo(BaseModel):
    """命令信息"""
    name: str           # 命令名（如 /clear）
    description: str    # 命令描述
    params: list[ParamInfo] | None = None  # 参数列表
```

### ShortcutInfo
```python
class ShortcutInfo(BaseModel):
    """快捷键信息"""
    key: str            # 快捷键（如 ctrl+enter）
    action: str         # 动作名称
    description: str    # 动作描述
```

### ActionInfo
```python
class ActionInfo(BaseModel):
    """动作信息"""
    id: str             # 动作 ID
    label: str          # 按钮标签
    icon: str           # 图标名称
    endpoint: str       # 触发的 API 端点
    method: str         # HTTP 方法
```

### StatsResponse
```python
class StatsResponse(BaseModel):
    """统计信息响应"""
    total_files: int
    total_chunks: int
    embedding_provider: str
    embedding_dimension: int
    persist_dir: str
    collection_name: str
```

### FileItem
```python
class FileItem(BaseModel):
    """文件信息"""
    filename: str
    filepath: str
    chunk_count: int | None = None
```

### ErrorResponse
```python
class ErrorResponse(BaseModel):
    """错误响应"""
    error: str
    code: str
```

## 模块设计

### app.py
**职责：** FastAPI 应用入口，配置 CORS，注册所有路由
**对外接口：** `app: FastAPI` 实例
**依赖：** routes 模块

### engine_adapter.py
**职责：** 将 ReActEngine.run() 的 yield chunk 解析为结构化 SSE 事件
**对外接口：**
```python
class EngineAdapter:
    def __init__(self, engine: ReActEngine):
        ...

    def run_stream(
        self,
        question: str,
        history: list[ChatMessage] | None = None,
        show_thought: bool = False,
    ) -> Generator[SSEEvent, None, None]:
        """执行推理，yield 结构化 SSE 事件"""
        ...
```
**依赖：** ReActEngine

**解析逻辑：**
- `⚙ tool_name(params)` → tool_call 事件
- `✓ tool_name Xs` / `✗ tool_name Xs error` → tool_result 事件
- 其他文本 → 根据上下文判断为 thought 或 answer
- 异常 → error 事件
- 结束 → done 事件

### routes/chat.py
**职责：** Chat 端点，SSE 流式响应
**对外接口：** `POST /api/v1/chat`
**依赖：** EngineAdapter

### routes/ingest.py
**职责：** 文件入库端点，SSE 流式进度
**对外接口：** `POST /api/v1/ingest`
**依赖：** StoreManager, ManifestManager

### routes/metadata.py
**职责：** 元数据接口（commands, shortcuts, actions）
**对外接口：**
- `GET /api/v1/commands`
- `GET /api/v1/shortcuts`
- `GET /api/v1/actions`
**依赖：** 无（静态数据）

### routes/status.py
**职责：** 状态查询接口
**对外接口：**
- `GET /api/v1/stats`
- `GET /api/v1/files`
**依赖：** StoreManager

### config.py
**职责：** API 配置管理
**对外接口：**
```python
@dataclass
class APIConfig:
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:*"])
```

## 模块交互

```
客户端请求
    │
    ▼
app.py (FastAPI)
    │
    ├──▶ routes/chat.py
    │        │
    │        ▼
    │    EngineAdapter
    │        │
    │        ▼
    │    ReActEngine.run()
    │        │
    │        ▼
    │    SSEEvent → EventSourceResponse
    │
    ├──▶ routes/ingest.py
    │        │
    │        ▼
    │    StoreManager.ingest_directory()
    │        │
    │        ▼
    │    SSEEvent → EventSourceResponse
    │
    ├──▶ routes/metadata.py → 静态数据
    │
    └──▶ routes/status.py
             │
             ▼
         StoreManager.stats() / list_files()
```

## 文件组织

```
src/api/
├── __init__.py
├── __main__.py          — uvicorn 启动入口
├── app.py               — FastAPI 应用、CORS、路由注册
├── config.py            — APIConfig 数据类
├── engine_adapter.py    — EngineAdapter 适配器
├── models.py            — Pydantic 请求/响应模型
└── routes/
    ├── __init__.py      — 路由聚合导出
    ├── chat.py          — Chat SSE 端点
    ├── ingest.py        — 入库 SSE 端点
    ├── metadata.py      — commands/shortcuts/actions
    └── status.py        — stats/files
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| Web 框架 | FastAPI | 原生支持 async、SSE、OpenAPI 文档，生态成熟 |
| SSE 实现 | sse-starlette | FastAPI 官方推荐，支持 EventSourceResponse |
| 数据验证 | Pydantic v2 | FastAPI 内置，自动文档生成 |
| 配置管理 | 复用 ConfigLoader | 统一配置入口，避免重复 |
| 适配器模式 | EngineAdapter | 解耦 ReAct 引擎和 API 层，引擎内部变化不影响 API |
| 路由划分 | 按功能分文件 | chat/ingest/metadata/status 各自独立，便于维护 |
| 错误格式 | JSON 结构化 | 统一错误处理，便于前端解析 |
| 启动方式 | uvicorn + __main__ | 支持 python -m 和命令行两种方式 |
| CORS | 白名单配置 | 安全可控，支持开发和生产环境 |
