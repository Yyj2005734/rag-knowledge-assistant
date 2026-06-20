# 工具模块（Tools）Plan

## 架构概览

```
src/tools/
├── __init__.py          — 导出所有工具类
├── base.py              — BaseTool 抽象基类 + ToolResult 数据结构
├── registry.py          — ToolRegistry 工具注册中心
├── knowledge_query.py   — KnowledgeQueryTool（查询知识库）
├── knowledge_save.py    — KnowledgeSaveTool（写入知识库）
└── web_search.py        — WebSearchTool（Tavily 联网搜索）
```

工具模块独立于上层（ReAct、LLM），通过依赖注入接收 StoreManager 等依赖。

## 核心数据结构

### ToolResult
```python
@dataclass
class ToolResult:
    """工具执行结果"""
    success: bool              # 执行是否成功
    output: str                # 工具返回的文本
    error: str | None = None   # 失败时的错误信息
    metadata: dict = field(default_factory=dict)  # 附加信息
    elapsed: float = 0.0       # 执行耗时（秒）
```

### BaseTool（抽象基类）
```python
class BaseTool(ABC):
    """工具抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述（给 LLM 看的）"""
        ...

    @property
    @abstractmethod
    def parameters(self) -> dict:
        """参数 schema（JSON Schema 格式）"""
        ...

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        ...

    def run(self, **kwargs) -> ToolResult:
        """包装执行方法，自动计时 + 终端显示"""
        ...
```

### ToolRegistry
```python
class ToolRegistry:
    """工具注册中心"""

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """注册工具"""
        ...

    def get(self, name: str) -> BaseTool | None:
        """按名获取工具"""
        ...

    def list_tools(self) -> list[BaseTool]:
        """列出所有工具"""
        ...

    def to_function_schema(self) -> list[dict]:
        """导出为 OpenAI 兼容的 tools 数组格式"""
        ...
```

## 模块设计

### base.py
**职责：** 定义 BaseTool 抽象基类和 ToolResult 数据结构
**对外接口：** BaseTool、ToolResult
**依赖：** rich.console（用于终端显示）

Tool 实现类继承 BaseTool，实现 name、description、properties、execute 四个抽象成员。BaseTool 提供 run() 包装方法，自动计时并调用 _print_calling/_print_success/_print_error 显示调用信息。

### registry.py
**职责：** 维护工具池，提供注册、获取、列出、导出功能
**对外接口：** ToolRegistry
**依赖：** base.py

to_function_schema() 将每个工具的 name、description、parameters 转换为 OpenAI function calling 格式：
```json
{
  "type": "function",
  "function": {
    "name": "tool_name",
    "description": "tool description",
    "parameters": { ... }
  }
}
```

### knowledge_query.py
**职责：** 封装现有 RAG 检索流程
**对外接口：** KnowledgeQueryTool
**依赖：** StoreManager（通过构造函数注入）

参数 schema：
```json
{
  "type": "object",
  "properties": {
    "question": {"type": "string", "description": "查询问题"},
    "top_k": {"type": "integer", "description": "返回结果数量", "default": 5}
  },
  "required": ["question"]
}
```

execute() 调用 StoreManager.query()，将 SearchResult 列表拼接为带来源标注的文本。

### knowledge_save.py
**职责：** 将文本内容写入知识库
**对外接口：** KnowledgeSaveTool
**依赖：** StoreManager（通过构造函数注入）

参数 schema：
```json
{
  "type": "object",
  "properties": {
    "content": {"type": "string", "description": "要保存的文本内容"},
    "filename": {"type": "string", "description": "文件名"},
    "source": {"type": "string", "description": "来源标识", "default": "manual"}
  },
  "required": ["content", "filename"]
}
```

execute() 调用 StoreManager.ingest_text()（需新增）。

### web_search.py
**职责：** 接入 Tavily API 联网搜索
**对外接口：** WebSearchTool
**依赖：** ConfigLoader（读取 tavily 配置）、CrossEncoderReranker（可选过滤）

参数 schema：
```json
{
  "type": "object",
  "properties": {
    "query": {"type": "string", "description": "搜索关键词"},
    "max_results": {"type": "integer", "description": "最大返回数量", "default": 5}
  },
  "required": ["query"]
}
```

execute() 流程：
1. 检查 API key 是否配置
2. 调用 Tavily Search API（HTTP POST）
3. 可选：Reranker 过滤低分结果
4. 拼接 title + url + snippet 返回

### StoreManager 新增 ingest_text()
**职责：** 接收纯文本字符串，手动分块 → embedding → 写入双索引
**对外接口：** ingest_text(content, filename, source) -> dict
**依赖：** 现有组件（chunker、embedding、hybrid_retriever）

实现逻辑：
1. 创建 DocumentMeta，filepath 设为 `__auto_saved__/{filename}`
2. 调用 _chunker.chunk() 分块
3. 调用 _embedding.embed_batch() 向量化
4. 调用 _hybrid_retriever.add() 写入双索引

## 模块交互

```
┌─────────────────────────────────────────────────────────┐
│                    调用方（ReAct/Web UI/MCP）              │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│                   ToolRegistry                           │
│  register() / get() / list_tools() / to_function_schema()│
└─────────────────────────────────────────────────────────┘
                           │
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│KnowledgeQueryTool│ │KnowledgeSaveTool│ │  WebSearchTool  │
│   execute()      │ │   execute()      │ │   execute()      │
└─────────────────┘ └─────────────────┘ └─────────────────┘
           │               │               │
           ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  StoreManager    │ │  StoreManager    │ │   Tavily API    │
│    .query()      │ │  .ingest_text()  │ │  (HTTP 调用)     │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 工具接口设计 | 属性 + 抽象方法 | name/description/parameters 用 @property，execute 用 @abstractmethod，符合 Python ABC 惯例 |
| 依赖注入 | 构造函数注入 | 工具不自己创建 StoreManager，由外部传入，便于测试和解耦 |
| 终端显示 | BaseTool.run() 包装 | 自动计时 + 显示调用信息，子类只需实现 execute() |
| Reranker 复用 | 复用 CrossEncoderReranker | 不重复造轮子，复用现有模型和打分逻辑 |
| ingest_text 路径标记 | `__auto_saved__/{filename}` | 与手动导入的文件路径区分，便于后续按来源过滤 |
| config 段名 | `tools` 而非 `react` | 工具模块独立，不绑定 ReAct |
| Tavily 调用方式 | HTTP 直接调用 | 不依赖 MCP，简单直接，减少外部依赖 |
