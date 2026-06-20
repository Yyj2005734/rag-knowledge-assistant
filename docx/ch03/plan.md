# RAG 问答系统 Plan

## 架构概览

在现有检索流程基础上，新增三个模块：

```
┌─────────────────────────────────────────────────────────────┐
│                      CLI (verify.py)                        │
│                         ask 命令                             │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    RAGPipeline                               │
│              串联检索和生成的编排器                            │
└─────────┬───────────────────────────────────────────────────┘
          │                           │
          ▼                           ▼
┌─────────────────────┐   ┌─────────────────────────────────┐
│   StoreManager      │   │       LLMGenerator               │
│   (已有，复用)       │   │   调用 LLM API 生成回答          │
│   负责向量检索        │   │   支持流式输出                    │
└─────────────────────┘   └─────────────────────────────────┘
          │                           │
          ▼                           ▼
┌─────────────────────┐   ┌─────────────────────────────────┐
│   FAISS 向量库       │   │   OpenAI 兼容 API               │
│   (已有)             │   │   (DeepSeek/mimo/其他)          │
└─────────────────────┘   └─────────────────────────────────┘
```

## 核心数据结构

### LLMConfig
LLM 配置数据结构：
```python
@dataclass
class LLMConfig:
    base_url: str          # API 地址，如 "https://api.deepseek.com"
    model: str             # 模型名称
    api_key: str           # API 密钥
    max_tokens: int = 2048 # 最大生成长度
```

### ChatMessage
对话消息结构（用于 OpenAI SDK）：
```python
@dataclass
class ChatMessage:
    role: str      # "system" | "user" | "assistant"
    content: str   # 消息内容
```

### AskResult
问答结果结构：
```python
@dataclass
class AskResult:
    answer: str                    # LLM 生成的回答
    sources: list[SearchResult]    # 引用的检索结果
```

## 模块设计

### LLMGenerator（新增）
**职责：** 封装 LLM API 调用，支持流式生成

**对外接口：**
```python
class LLMGenerator:
    def __init__(self, config: LLMConfig): ...
    def generate(self, messages: list[ChatMessage], stream: bool = True) -> Generator[str, None, None]: ...
```

**依赖：** openai SDK

---

### PromptBuilder（新增）
**职责：** 构建问答 Prompt

**对外接口：**
```python
class PromptBuilder:
    @staticmethod
    def build(question: str, contexts: list[SearchResult]) -> list[ChatMessage]: ...
```

**依赖：** 无

---

### RAGPipeline（新增）
**职责：** 串联检索和生成，提供统一问答接口

**对外接口：**
```python
class RAGPipeline:
    def __init__(self, store_manager: StoreManager, generator: LLMGenerator): ...
    def run(self, question: str, top_k: int = 5) -> Generator[str, None, None]: ...
```

**依赖：** StoreManager、LLMGenerator、PromptBuilder

---

### ConfigLoader（修改）
**职责：** 新增 LLM 配置加载能力

**新增接口：**
```python
def get_llm_config(self) -> LLMConfig: ...
```

**变更：** 新增 `llm` 配置段解析，支持环境变量覆盖

---

### verify.py（修改）
**职责：** 新增 `ask` 子命令

**变更：** 新增 `cmd_ask()` 函数

## 文件组织

```
knowledge_rag/
├── src/
│   ├── generator/              # 新增：LLM 生成器模块
│   │   ├── __init__.py
│   │   └── llm.py             # LLMGenerator、LLMConfig
│   ├── pipeline/               # 新增：Pipeline 编排模块
│   │   ├── __init__.py
│   │   └── rag.py             # RAGPipeline
│   ├── prompt/                 # 新增：Prompt 构建模块
│   │   ├── __init__.py
│   │   └── builder.py         # PromptBuilder
│   ├── config/
│   │   └── loader.py           # 修改：新增 get_llm_config()
│   └── manager/
│       └── store_manager.py    # 不变，复用
├── config/
│   └── default.yaml            # 修改：新增 llm 配置段
└── scripts/
    └── verify.py               # 修改：新增 ask 命令
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| LLM SDK | openai | DeepSeek/mimo 均兼容 OpenAI 接口，生态成熟 |
| 流式输出 | Streaming | 用户体验好，避免长时间等待 |
| Prompt 格式 | messages 列表 | 符合 OpenAI Chat API 规范 |
| 配置优先级 | 环境变量 > 配置文件 | 安全性，API Key 不入代码库 |
| Pipeline 返回值 | Generator | 支持流式输出，逐 token 打印 |
| 检索复用 | StoreManager | 避免重复实现，保持单一职责 |
