# 知识问答系统 - Embedding 向量化与向量存储模块 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 修改 | `requirements.txt` | 添加新依赖 |
| 新建 | `src/embedding/__init__.py` | Embedding 包初始化 |
| 新建 | `src/embedding/base.py` | BaseEmbedding 抽象基类 |
| 新建 | `src/embedding/local.py` | LocalEmbedding 实现 |
| 新建 | `src/embedding/factory.py` | EmbeddingFactory |
| 新建 | `src/vectorstore/__init__.py` | VectorStore 包初始化 |
| 新建 | `src/vectorstore/base.py` | BaseVectorStore 抽象基类 |
| 新建 | `src/vectorstore/chroma.py` | ChromaVectorStore 实现 |
| 新建 | `src/manager/__init__.py` | Manager 包初始化 |
| 新建 | `src/manager/store_manager.py` | StoreManager 编排器 |
| 修改 | `src/config/loader.py` | 添加 EmbeddingConfig 和 StoreConfig |
| 修改 | `config/default.yaml` | 添加 embedding/vectorstore 配置 |
| 修改 | `scripts/verify.py` | 扩展验证脚本 |

---

## T1: 更新依赖

**文件：** `requirements.txt`
**依赖：** 无
**步骤：**
1. 在 requirements.txt 中添加以下依赖：
   - sentence-transformers>=2.2.0
   - chromadb>=0.4.0

**验证：** `pip install -r requirements.txt` 安装成功

---

## T2: 定义 Embedding 抽象基类

**文件：** `src/embedding/__init__.py`, `src/embedding/base.py`
**依赖：** 无
**步骤：**
1. 创建 src/embedding/__init__.py
2. 在 src/embedding/base.py 中定义 EmbeddingConfig 数据类
3. 定义 BaseEmbedding 抽象基类，包含 embed、embed_batch、dimension 方法

**验证：** `python -c "from src.embedding.base import BaseEmbedding; print('OK')"`

---

## T3: 实现本地 Embedding

**文件：** `src/embedding/local.py`
**依赖：** T2
**步骤：**
1. 在 src/embedding/local.py 中实现 LocalEmbedding 类
2. 使用 sentence-transformers 加载本地模型
3. 实现 embed、embed_batch、dimension 方法
4. 处理模型不存在的情况，给出下载指引

**验证：** `python -c "from src.embedding.local import LocalEmbedding; print('OK')"`

---

## T4: 实现 Embedding 工厂

**文件：** `src/embedding/factory.py`
**依赖：** T2, T3
**步骤：**
1. 在 src/embedding/factory.py 中实现 EmbeddingFactory
2. 实现 create 静态方法，根据 provider 创建对应实现
3. 注册 "local" provider

**验证：** `python -c "from src.embedding.factory import EmbeddingFactory; print('OK')"`

---

## T5: 定义 VectorStore 抽象基类

**文件：** `src/vectorstore/__init__.py`, `src/vectorstore/base.py`
**依赖：** 无
**步骤：**
1. 创建 src/vectorstore/__init__.py
2. 在 src/vectorstore/base.py 中定义 StoreConfig 数据类
3. 定义 SearchResult 数据类
4. 定义 BaseVectorStore 抽象基类，包含 add、search、delete_by_source、list_sources、count 方法

**验证：** `python -c "from src.vectorstore.base import BaseVectorStore, SearchResult; print('OK')"`

---

## T6: 实现 ChromaDB 向量存储

**文件：** `src/vectorstore/chroma.py`
**依赖：** T5
**步骤：**
1. 在 src/vectorstore/chroma.py 中实现 ChromaVectorStore 类
2. 使用 chromadb 实现本地持久化
3. 实现 add、search、delete_by_source、list_sources、count 方法
4. 支持元数据过滤

**验证：** `python -c "from src.vectorstore.chroma import ChromaVectorStore; print('OK')"`

---

## T7: 扩展配置

**文件：** `src/config/loader.py`, `config/default.yaml`
**依赖：** 无
**步骤：**
1. 在 src/config/loader.py 中添加 EmbeddingConfig 和 StoreConfig 数据类
2. 在 ConfigLoader 中添加 get_embedding_config 和 get_store_config 方法
3. 在 config/default.yaml 中添加 embedding 和 vectorstore 配置项

**验证：** `python -c "from src.config.loader import ConfigLoader; c = ConfigLoader(); print(c.get_embedding_config())"`

---

## T8: 实现 StoreManager

**文件：** `src/manager/__init__.py`, `src/manager/store_manager.py`
**依赖：** T4, T6, T7
**步骤：**
1. 创建 src/manager/__init__.py
2. 在 src/manager/store_manager.py 中实现 StoreManager 类
3. 实现 ingest 方法（解析→分块→向量化→入库）
4. 实现 query 方法（查询→向量化→检索）
5. 实现 list_files、delete_file、stats 方法

**验证：** `python -c "from src.manager.store_manager import StoreManager; print('OK')"`

---

## T9: 扩展验证脚本

**文件：** `scripts/verify.py`
**依赖：** T8
**步骤：**
1. 更新 scripts/verify.py，添加 ingest 和 query 命令
2. 支持 `python scripts/verify.py ingest <文件路径>` 入库
3. 支持 `python scripts/verify.py query <查询文本>` 检索
4. 打印完整流程结果

**验证：** `python scripts/verify.py ingest docx/项目流程.docx` 入库成功

---

## 执行顺序

```
T1 ─┬─→ T2 ─┬─→ T3 ─┐
    │        │       │
    │        └─→ T4 ─┤
    │                │
    └─→ T5 ─┬─→ T6 ─┤
            │       │
            └───────┤
                    │
T7 ────────────────┤
                    │
                    ▼
                 T8 ─→ T9
```

**关键路径：** T1 → T2 → T3 → T4 → T8 → T9
**可并行：** T2 和 T5 和 T7 可并行，T3 和 T6 可并行
