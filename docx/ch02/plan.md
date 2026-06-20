# 知识问答系统 - Embedding 向量化与向量存储模块 Plan

## 架构概览

系统在现有文档解析与分块模块基础上，新增 Embedding 和 VectorStore 两个模块，并通过 StoreManager 进行编排：

```
┌─────────────────────────────────────────────────────────────────┐
│                       验证脚本层 (scripts/)                       │
│                         verify.py                                │
├─────────────────────────────────────────────────────────────────┤
│                       编排层 (src/manager/)                      │
│                       store_manager.py                           │
├─────────────────────────────────────────────────────────────────┤
│         ┌───────────────────┴───────────────────┐               │
│         │                                       │               │
│  ┌──────▼──────┐                         ┌──────▼──────┐       │
│  │  embedding/ │                         │ vectorstore/│       │
│  │  ┌────────┐ │                         │  ┌────────┐ │       │
│  │  │ base   │ │                         │  │ base   │ │       │
│  │  │ local  │ │                         │  │ chroma │ │       │
│  │  │ openai │ │                         │  └────────┘ │       │
│  │  └────────┘ │                         └─────────────┘       │
│  └─────────────┘                                                │
├─────────────────────────────────────────────────────────────────┤
│                    现有模块 (ch01 已实现)                         │
│         parsers/ │ chunker/ │ metadata/ │ config/               │
└─────────────────────────────────────────────────────────────────┘
```

- **embedding/**: Embedding 模块，负责文本向量化
- **vectorstore/**: 向量存储模块，负责向量入库和检索
- **manager/**: 编排层，封装完整流程

## 核心数据结构

### EmbeddingResult

```python
@dataclass
class EmbeddingResult:
    text: str           # 原始文本
    embedding: list[float]  # 向量
    metadata: DocumentMeta  # 关联的元数据
```

### SearchResult

```python
@dataclass
class SearchResult:
    content: str        # 文本块内容
    metadata: DocumentMeta  # 文档元数据
    chunk_index: int    # 块序号
    score: float        # 相似度分数（0-1，越高越相似）
```

### StoreConfig

```python
@dataclass
class StoreConfig:
    persist_dir: str        # 持久化目录，默认 ".rag/chroma"
    collection_name: str    # 集合名称，默认 "knowledge_rag"
```

### EmbeddingConfig

```python
@dataclass
class EmbeddingConfig:
    provider: str           # 提供商，"local" 或 "openai"
    model_path: str         # 本地模型路径
    batch_size: int         # 批处理大小，默认 32
    device: str             # 设备，"cpu" 或 "cuda"
```

## 模块设计

### embedding/base.py - Embedding 抽象基类

**职责：** 定义 Embedding 接口

**对外接口：**
```python
class BaseEmbedding(ABC):
    @abstractmethod
    def embed(self, text: str) -> list[float]: ...
    
    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
    
    @abstractmethod
    def dimension(self) -> int: ...
```

**依赖：** 无

---

### embedding/local.py - 本地 Embedding 实现

**职责：** 使用 sentence-transformers 加载本地模型

**对外接口：**
```python
class LocalEmbedding(BaseEmbedding):
    def __init__(self, config: EmbeddingConfig): ...
    def embed(self, text: str) -> list[float]: ...
    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...
    def dimension(self) -> int: ...
```

**依赖：** sentence-transformers, EmbeddingConfig

---

### embedding/factory.py - Embedding 工厂

**职责：** 根据配置创建 Embedding 实例

**对外接口：**
```python
class EmbeddingFactory:
    @staticmethod
    def create(config: EmbeddingConfig) -> BaseEmbedding: ...
```

**依赖：** BaseEmbedding, LocalEmbedding

---

### vectorstore/base.py - VectorStore 抽象基类

**职责：** 定义向量存储接口

**对外接口：**
```python
class BaseVectorStore(ABC):
    @abstractmethod
    def add(self, texts: list[str], embeddings: list[list[float]], 
            metadatas: list[DocumentMeta]) -> None: ...
    
    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 5,
               filter_metadata: dict = None) -> list[SearchResult]: ...
    
    @abstractmethod
    def delete_by_source(self, filepath: str) -> int: ...
    
    @abstractmethod
    def list_sources(self) -> list[str]: ...
    
    @abstractmethod
    def count(self) -> int: ...
```

**依赖：** DocumentMeta, SearchResult

---

### vectorstore/chroma.py - ChromaDB 实现

**职责：** 使用 ChromaDB 实现向量存储

**对外接口：**
```python
class ChromaVectorStore(BaseVectorStore):
    def __init__(self, config: StoreConfig): ...
    def add(self, texts, embeddings, metadatas) -> None: ...
    def search(self, query_embedding, top_k, filter_metadata) -> list[SearchResult]: ...
    def delete_by_source(self, filepath) -> int: ...
    def list_sources(self) -> list[str]: ...
    def count(self) -> int: ...
```

**依赖：** chromadb, StoreConfig

---

### manager/store_manager.py - StoreManager 编排器

**职责：** 封装完整流程

**对外接口：**
```python
class StoreManager:
    def __init__(self, embedding_config: EmbeddingConfig, 
                 store_config: StoreConfig): ...
    
    def ingest(self, filepath: str) -> dict:
        """入库流程：解析→分块→向量化→入库"""
    
    def ingest_directory(self, dirpath: str, pattern: str = "*.docx") -> dict:
        """批量入库"""
    
    def query(self, question: str, top_k: int = 5, 
              filter_metadata: dict = None) -> list[SearchResult]:
        """查询流程：查询→向量化→检索"""
    
    def list_files(self) -> list[str]: ...
    
    def delete_file(self, filepath: str) -> int: ...
    
    def stats(self) -> dict: ...
```

**依赖：** ParserFactory, TextChunker, EmbeddingFactory, BaseVectorStore

## 模块交互

### 入库流程

```
┌─────────────────────────────────────────────────────────────┐
│                    StoreManager.ingest()                    │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│ ParserFactory │    │ TextChunker   │    │  Embedding    │
│ .get_parser() │    │ .chunk()      │    │  .embed_batch()│
└───────┬───────┘    └───────┬───────┘    └───────┬───────┘
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│  ParseResult  │───▶│  TextBlock[]  │───▶│  Embedding[]  │
└───────────────┘    └───────────────┘    └───────┬───────┘
                                                  │
                                                  ▼
                                          ┌───────────────┐
                                          │  VectorStore  │
                                          │    .add()     │
                                          └───────────────┘
```

### 查询流程

```
┌─────────────────────────────────────────────────────────────┐
│                   StoreManager.query()                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌───────────────┐
                    │  Embedding    │
                    │   .embed()    │
                    └───────┬───────┘
                            │
                            ▼
                    ┌───────────────┐
                    │  VectorStore  │
                    │   .search()   │
                    └───────┬───────┘
                            │
                            ▼
                    ┌───────────────┐
                    │ SearchResult[]│
                    └───────────────┘
```

## 文件组织

```
knowledge_rag/
├── src/
│   ├── __init__.py
│   ├── parsers/              # 已有
│   ├── chunker/              # 已有
│   ├── metadata/             # 已有
│   ├── config/               # 已有
│   ├── embedding/            # 新增
│   │   ├── __init__.py
│   │   ├── base.py           # BaseEmbedding 抽象基类
│   │   ├── local.py          # LocalEmbedding 实现
│   │   └── factory.py        # EmbeddingFactory
│   ├── vectorstore/          # 新增
│   │   ├── __init__.py
│   │   ├── base.py           # BaseVectorStore 抽象基类
│   │   └── chroma.py         # ChromaVectorStore 实现
│   └── manager/              # 新增
│       ├── __init__.py
│       └── store_manager.py  # StoreManager
├── config/
│   └── default.yaml          # 扩展 embedding/vectorstore 配置
├── models/                   # 新增
│   └── bge-small-zh-v1.5/    # 本地 Embedding 模型
├── .rag/                     # 新增
│   └── chroma/               # ChromaDB 持久化目录
├── scripts/
│   └── verify.py             # 扩展验证脚本
├── docx/
│   ├── ch01/                 # 第一步文档
│   └── ch02/                 # 第二步文档
│       ├── spec.md
│       ├── plan.md
│       ├── task.md
│       └── checklist.md
└── requirements.txt          # 扩展依赖
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| Embedding 模型 | BAAI/bge-small-zh-v1.5 | 中文优化，小模型（90MB），性能好 |
| 向量库 | ChromaDB | 轻量级，支持本地持久化，API 简洁 |
| 模型加载 | sentence-transformers | 成熟稳定，支持多种模型格式 |
| 持久化目录 | .rag/chroma | 隐藏目录，不污染项目结构 |
| 工厂模式 | EmbeddingFactory + VectorStore | 便于扩展新的实现 |
| 配置合并 | 扩展现有 default.yaml | 统一管理，减少配置文件数量 |
