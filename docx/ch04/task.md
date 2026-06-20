# 混合检索 + 重排序 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 修改 | `src/config/loader.py` | 新增 BM25Config, RerankerConfig, HybridConfig 及 getter |
| 新建 | `src/retriever/__init__.py` | retriever 包初始化 |
| 新建 | `src/retriever/tokenizer.py` | JiebaTokenizer 中文分词 |
| 新建 | `src/retriever/bm25.py` | BM25Retriever 关键词检索 |
| 新建 | `src/retriever/fusion.py` | RRFFusion 融合排序 |
| 新建 | `src/retriever/reranker.py` | CrossEncoderReranker 重排序 |
| 新建 | `src/retriever/hybrid.py` | HybridRetriever 混合检索编排器 |
| 修改 | `src/manager/store_manager.py` | 接入 HybridRetriever |
| 修改 | `requirements.txt` | 新增 jieba, rank_bm25 |

## T1: 配置扩展

**文件：** `src/config/loader.py`
**依赖：** 无
**步骤：**
1. 在文件顶部的数据类区域新增 BM25Config、RerankerConfig、HybridConfig 三个 dataclass
2. 在 ConfigLoader 类中新增 get_bm25_config()、get_reranker_config()、get_hybrid_config() 三个方法
3. 每个 getter 从 self._config 对应段读取配置，缺失时使用默认值

**验证：** `python -c "from src.config.loader import ConfigLoader; c = ConfigLoader(); print(c.get_bm25_config()); print(c.get_reranker_config()); print(c.get_hybrid_config())"` 输出三个配置对象

## T2: 分词器

**文件：** `src/retriever/__init__.py`, `src/retriever/tokenizer.py`
**依赖：** 无
**步骤：**
1. 创建 `src/retriever/__init__.py`，内容为包 docstring
2. 创建 `src/retriever/tokenizer.py`，实现 JiebaTokenizer 类
3. tokenize(text) 方法：调用 jieba.lcut 进行分词，过滤停用词（空格、标点等），返回词项列表

**验证：** `python -c "from src.retriever.tokenizer import JiebaTokenizer; t = JiebaTokenizer(); print(t.tokenize('向量检索是RAG系统的核心组件'))"` 输出分词列表

## T3: BM25 检索器

**文件：** `src/retriever/bm25.py`
**依赖：** T2
**步骤：**
1. 实现 BM25Retriever 类，内部持有 JiebaTokenizer 和 rank_bm25 的 BM25Okapi 实例
2. 实现 build_index(texts)：对文本列表分词，构建 BM25 索引
3. 实现 add_texts(texts)：追加文本到索引（重建索引）
4. 实现 remove_by_ids(doc_ids)：按序号移除文本（重建索引）
5. 实现 search(query, top_k)：对查询分词，返回 Top-K SearchResult
6. 实现 count()：返回索引文档块数量

**验证：** `python -c "from src.retriever.bm25 import BM25Retriever; r = BM25Retriever(); r.build_index(['向量检索', '关键词检索', '混合检索']); print(r.search('向量', top_k=2))"` 返回排序后的 SearchResult

## T4: RRF 融合

**文件：** `src/retriever/fusion.py`
**依赖：** 无
**步骤：**
1. 实现 RRFFusion 类
2. 实现 fuse(results_list, k=60) 方法：
   - 遍历每路检索结果，为每个文档计算 RRF 分数：score = Σ weight_i / (k + rank_i)
   - 按分数降序排序，返回融合后的结果列表
   - 对相同文档（通过 content + chunk_index 去重）合并分数
3. 支持通过 vector_weight 和 bm25_weight 配置各路权重

**验证：** `python -c "from src.retriever.fusion import RRFFusion; from src.vectorstore.base import SearchResult; from src.metadata.extractor import DocumentMeta; r1 = [SearchResult('a', DocumentMeta('f','p','.txt'), 0, 0.9)]; r2 = [SearchResult('a', DocumentMeta('f','p','.txt'), 0, 5.0)]; f = RRFFusion(); print(f.fuse([r1, r2]))"` 相同文档分数合并

## T5: Reranker

**文件：** `src/retriever/reranker.py`
**依赖：** 无
**步骤：**
1. 实现 CrossEncoderReranker 类，持有 model_name 和 _model（初始 None）
2. 实现 _load_model()：懒加载，首次调用时用 sentence_transformers 加载交叉编码器
3. 实现 rerank(query, results, top_n) 方法：
   - 懒加载模型
   - 构建 query-document 对，调用模型打分
   - 按新分数降序排序，返回 Top-N 结果
4. 模型加载失败时记录日志，返回原始排序（降级）

**验证：** `python -c "from src.retriever.reranker import CrossEncoderReranker; r = CrossEncoderReranker('BAAI/bge-reranker-base'); print('模型未加载:', r._model is None)"` 输出 True（懒加载验证）

## T6: HybridRetriever

**文件：** `src/retriever/hybrid.py`
**依赖：** T1, T2, T3, T4, T5
**步骤：**
1. 实现 HybridRetriever 类，持有 FaissVectorStore、BM25Retriever、RRFFusion、CrossEncoderReranker 的引用
2. 实现 _build_bm25_index()：从 FaissVectorStore 的 _documents 重建 BM25 索引
3. 实现 search(query, top_k, filter_metadata)：
   - 向量检索（try-except，失败置空）
   - BM25 检索（try-except，失败置空）
   - RRF 融合
   - Reranker 重排序
   - 返回最终结果
4. 实现 add(texts, embeddings, metadatas, chunk_indices)：同时写入两路索引
5. 实现 remove_by_source(filepath)：同时从两路索引删除
6. 实现 count()：返回向量索引数量

**验证：** `python -c "from src.retriever.hybrid import HybridRetriever; from src.config.loader import ConfigLoader; print('HybridRetriever 导入成功')"` 导入无报错

## T7: StoreManager 集成

**文件：** `src/manager/store_manager.py`
**依赖：** T1, T6
**步骤：**
1. 在 __init__ 中创建 HybridRetriever，传入 FaissVectorStore 和配置
2. 修改 ingest()：调用 HybridRetriever.add() 替代直接调用 _vector_store.add()
3. 修改 query()：调用 HybridRetriever.search() 替代直接调用 _vector_store.search()
4. 修改 delete_file()：调用 HybridRetriever.remove_by_source()
5. 修改 stats()：通过 HybridRetriever.count() 获取数量
6. 保持所有方法签名不变

**验证：** `python -c "from src.manager.store_manager import StoreManager; print('StoreManager 导入成功')"` 导入无报错

## T8: 依赖更新

**文件：** `requirements.txt`
**依赖：** 无
**步骤：**
1. 在 requirements.txt 末尾新增：
   - `jieba>=0.42.1`
   - `rank-bm25>=0.2.2`

**验证：** `pip install -r requirements.txt` 安装成功，无冲突

## 执行顺序

```
T1（配置）→ T2（分词器）→ T3（BM25）→ T6（HybridRetriever）→ T7（集成）
                              ↘
T4（RRF，可并行）────────────↗
T5（Reranker，可并行）──────↗
T8（依赖，可并行）
```
