# 混合检索 + 重排序 Spec

## 背景

当前系统使用 FAISS 纯向量检索，存在一个核心短板：精确术语匹配容易遗漏。例如用户搜索"ISO 9001 认证流程"，向量检索可能返回语义相近但不含"ISO 9001"这个关键词的文档块，而真正包含该术语的文档块可能因语义距离较远而被排在后面。

BM25 关键词检索恰好互补——它基于词频和逆文档频率，对精确术语匹配非常强。将两者结合，再用 RRF 融合排序，最后过一遍 Reranker 精排，可以显著提升检索质量。

## 目标

- 将单一向量检索升级为混合检索 + 重排序
- 保持对外接口完全兼容，调用方代码无需改动
- 新增配置项，权重和参数可调

## 功能需求

- F1: 中文分词模块 — 使用 jieba 对文档块文本做分词预处理，生成词项列表，供 BM25 建立倒排索引使用
- F2: BM25 检索器 — 基于 rank_bm25 库实现关键词检索，输入分词后的文档块建立索引，查询时对问题分词后返回 Top-K 结果及 BM25 分数
- F3: RRF 融合排序 — 将向量检索和 BM25 检索的结果按 Reciprocal Rank Fusion 算法合并，公式：score = Σ 1/(k + rank_i)，其中 k 为常数（默认 60），两条路都命中的文档排名更靠前
- F4: Reranker 重排序 — 使用 sentence-transformers 加载 BAAI/bge-reranker-base 交叉编码器，对融合后的 Top-K 结果做交叉编码打分，按新分数重新排序，输出最终的 Top-N 结果
- F5: 检索器重构 — 将现有的纯向量检索流程升级为混合检索流程：向量检索 → BM25 检索 → RRF 融合 → Reranker 重排序，对外接口 StoreManager.query() 签名不变
- F6: 配置扩展 — config.yaml 新增 bm25 段（tokenizer、top_k）、reranker 段（model、top_n）、hybrid 段（vector_weight、bm25_weight、rrf_k）
- F7: BM25 索引生命周期 — BM25 索引采用仅内存模式，每次启动时从 FaissVectorStore 持久化的元数据中加载所有文档块文本，经 jieba 分词后构建索引
- F8: 自动降级 — 当向量检索或 BM25 某一方失败时，自动降级为使用另一方的单独结果，不抛异常

## 非功能需求

- N1: 性能 — 混合检索整体延迟控制在合理范围内，1 万块以内索引量下不超过纯向量检索的 3 倍
- N2: 可配置性 — 所有新增组件参数均可通过 config.yaml 调整，无需修改代码
- N3: 可观测性 — 检索过程关键指标（各阶段耗时、结果数量）通过日志输出
- N4: 依赖隔离 — 新增依赖（jieba、rank_bm25）加入 requirements.txt，不与现有依赖冲突
- N5: 懒加载 — Reranker 模型在第一次查询时才加载到内存，不查询就不加载

## 不做的事

- 查询改写（Query Rewriting）— 不在检索前对用户问题做扩展或改写
- 父子块检索（Parent-Child Chunk Retrieval）— 不引入文档块层级关系
- 元数据过滤增强 — 保持现有的 filter_metadata 机制，不新增过滤维度
- 文档解析器改动 — 现有 PDF/DOCX 解析器不动
- 分块策略改动 — 现有 TextChunker 不动
- LLM 生成环节改动 — PromptBuilder 和 LLMGenerator 不动

## 验收标准

- AC1: BM25 分词正确性 — jieba 对中文文档块分词后，能正确识别专业术语，分词结果可供 BM25 使用
- AC2: BM25 检索结果 — 对含有精确关键词的查询，BM25 能返回包含该关键词的文档块，且分数合理
- AC3: RRF 融合效果 — 同一篇文档块同时被向量检索和 BM25 命中时，其融合排名应高于仅被一方命中的文档块
- AC4: Reranker 排序效果 — Reranker 能区分语义相关性和精确匹配性，对融合结果重新排序后最相关的文档块排在前面
- AC5: 接口兼容性 — StoreManager.query() 签名不变，RAGPipeline.run() 无需修改即可使用混合检索
- AC6: 配置生效 — 修改 config.yaml 中的 bm25/reranker/hybrid 段后，系统行为按配置变化
- AC7: 降级行为 — 当 FAISS 索引为空时，系统仍能通过 BM25 返回结果；反之亦然
- AC8: 日志可观测 — 检索时能在日志中看到各阶段的耗时和结果数量
- AC9: 依赖安装 — pip install -r requirements.txt 能正确安装 jieba 和 rank_bm25，不与现有依赖冲突
