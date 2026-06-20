# 混合检索 + 重排序 Plan

## 架构概览

**现有架构**
```
StoreManager
  ├── LocalEmbedding        (向量化)
  ├── FaissVectorStore      (向量存储+检索)
  └── TextChunker           (分块)
```
查询路径：`StoreManager.query() → embed → FaissVectorStore.search()`

**升级后架构**
```
StoreManager
  ├── LocalEmbedding        (向量化，不变)
  ├── FaissVectorStore      (向量存储+检索，不变)
  ├── TextChunker           (分块，不变)
  └── HybridRetriever       (新增：混合检索编排器)
        ├── FaissVectorStore  (引用，用于向量检索)
        ├── BM25Retriever     (新增：关键词检索)
        │     └── JiebaTokenizer  (新增：中文分词)
        ├── RRFFusion         (新增：融合排序)
        └── CrossEncoderReranker  (新增：重排序)
```
查询路径：`StoreManager.query() → embed → HybridRetriever.search()`
→ 向量检索 + BM25 检索 → RRF 融合 → Reranker 重排序

## 核心数据结构

### TokenizedText
```python
@dataclass
class TokenizedText:
    """分词结果"""
    original: str          # 原始文本
    tokens: list[str]      # 分词后的词项列表
    doc_id: int            # 文档块在索引中的序号
```

### SearchResult（复用现有）
现有 SearchResult 不变，BM25 检索也复用同一数据结构，通过 score 字段承载 BM25 分数。

### 配置数据结构
```python
@dataclass
class BM25Config:
    """BM25 配置"""
    tokenizer: str = "jieba"    # 分词器选择
    top_k: int = 10             # BM25 返回结果数量

@dataclass
class RerankerConfig:
    """Reranker 配置"""
    model: str = "BAAI/bge-reranker-base"  # 模型路径/名称
    top_n: int = 5              # 重排序后保留数量

@dataclass
class HybridConfig:
    """混合检索配置"""
    vector_weight: float = 0.5  # 向量检索权重
    bm25_weight: float = 0.5    # BM25 检索权重
    rrf_k: int = 60             # RRF 常数 k
```

## 模块设计

### JiebaTokenizer
**职责：** 对中文文本进行分词
**对外接口：** `tokenize(text: str) -> list[str]`
**依赖：** jieba

### BM25Retriever
**职责：** 基于 rank_bm25 实现关键词检索
**对外接口：**
- `build_index(texts: list[str]) -> None` — 从文本列表构建索引
- `add_texts(texts: list[str]) -> None` — 追加文本到索引
- `remove_by_ids(doc_ids: list[int]) -> None` — 按序号移除文本
- `search(query: str, top_k: int) -> list[SearchResult]` — 关键词检索
- `count() -> int` — 返回索引中的文档块数量
**依赖：** rank_bm25, JiebaTokenizer

### RRFFusion
**职责：** 将多路检索结果按 RRF 算法融合
**对外接口：**
- `fuse(results_list: list[list[SearchResult]], k: int = 60) -> list[SearchResult]`
**依赖：** 无

### CrossEncoderReranker
**职责：** 使用交叉编码器对检索结果重排序
**对外接口：**
- `rerank(query: str, results: list[SearchResult], top_n: int) -> list[SearchResult]`
**依赖：** sentence-transformers（懒加载）

### HybridRetriever
**职责：** 混合检索编排器，内部协调向量检索、BM25、RRF、Reranker
**对外接口：**
- `search(query: str, top_k: int, filter_metadata: dict | None) -> list[SearchResult]` — 混合检索
- `add(texts: list[str], embeddings: list[list[float]], metadatas: list[DocumentMeta], chunk_indices: list[int]) -> None` — 同时写入向量索引和 BM25 索引
- `remove_by_source(filepath: str) -> int` — 同时从两路索引中删除
- `count() -> int` — 返回总文档块数量
**依赖：** FaissVectorStore, BM25Retriever, RRFFusion, CrossEncoderReranker

## 模块交互

### 查询流程
```
RAGPipeline.run(question)
  └── StoreManager.query(question)
        ├── query_embedding = LocalEmbedding.embed(question)
        └── HybridRetriever.search(question, top_k)
              ├── vector_results = FaissVectorStore.search(query_embedding, top_k)
              ├── bm25_results = BM25Retriever.search(question, top_k)
              │     └── JiebaTokenizer.tokenize(question)
              ├── fused_results = RRFFusion.fuse([vector_results, bm25_results])
              └── final_results = CrossEncoderReranker.rerank(question, fused_results, top_n)
```

### 入库流程
```
StoreManager.ingest(filepath)
  ├── 解析 → 分块 → 向量化（不变）
  └── HybridRetriever.add(texts, embeddings, metadatas, chunk_indices)
        ├── FaissVectorStore.add(texts, embeddings, metadatas, chunk_indices)
        └── BM25Retriever.add_texts(texts)
```

### 删除流程
```
StoreManager.delete_file(filepath)
  └── HybridRetriever.remove_by_source(filepath)
        ├── FaissVectorStore.delete_by_source(filepath)
        └── BM25Retriever.remove_by_ids(...)
```

### 降级策略
向量检索或 BM25 任一方抛异常时，HybridRetriever 捕获异常，返回另一方的结果。两方都失败则返回空列表。

## 文件组织

```
src/
├── retriever/                    (新增目录)
│   ├── __init__.py
│   ├── tokenizer.py              — JiebaTokenizer
│   ├── bm25.py                   — BM25Retriever
│   ├── fusion.py                 — RRFFusion
│   ├── reranker.py               — CrossEncoderReranker
│   └── hybrid.py                 — HybridRetriever
├── config/
│   └── loader.py                 (修改：新增 BM25Config, RerankerConfig, HybridConfig)
├── manager/
│   └── store_manager.py          (修改：接入 HybridRetriever)
└── vectorstore/
    └── faiss_store.py            (不变)
```

**修改文件说明：**
- `src/config/loader.py`：新增三个配置数据类和对应的 getter 方法
- `src/manager/store_manager.py`：初始化 HybridRetriever，query/ingest/delete 方法委托给它
- `requirements.txt`：新增 jieba 和 rank_bm25

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| BM25 索引策略 | 仅内存，启动时重建 | 实现简单，文档量不大时重建开销可接受，避免索引一致性问题 |
| Reranker 加载方式 | 懒加载 | 与现有 LocalEmbedding 模式一致，不查询就不加载 |
| 降级策略 | 自动降级 | 保证查询始终有结果，提高系统可用性 |
| 接口兼容性 | StoreManager.query() 签名不变 | 调用方代码无需改动，RAGPipeline 等上层组件无感知 |
| RRF 权重 | 通过 vector_weight/bm25_weight 配置 | 允许用户调整两路检索的相对重要性 |
| 分词器 | jieba，可扩展 | 中文分词成熟方案，tokenizer 配置项允许未来替换 |
| 模块拆分 | 5 个独立模块 | 单一职责，便于单独测试和未来替换 |
