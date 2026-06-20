# 混合检索 + 重排序 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [x] **BM25 分词模块已实现** — 证据：`tests/test_hybrid_retrieval.py` 测试 1 通过，jieba 正确分词
- [x] **BM25 检索器已实现** — 证据：测试 2 通过，BM25 能检索到包含关键词的文档块
- [x] **RRF 融合已实现** — 证据：测试 3 通过，两路都命中的文档排名最前
- [x] **Reranker 已实现** — 证据：测试 4 通过，懒加载验证成功
- [x] **HybridRetriever 已实现** — 证据：测试 6 通过，导入和接口验证成功

## 配置

- [x] **BM25Config 可用** — 证据：测试 5 通过，ConfigLoader 正确返回 BM25Config
- [x] **RerankerConfig 可用** — 证据：测试 5 通过，ConfigLoader 正确返回 RerankerConfig
- [x] **HybridConfig 可用** — 证据：测试 5 通过，ConfigLoader 正确返回 HybridConfig

## 集成

- [x] **StoreManager.query() 签名不变** — 证据：测试 6 通过，签名保持 (question, top_k, filter_metadata)
- [x] **HybridRetriever 内部编排四步流程** — 证据：search_with_embedding 方法已实现
- [x] **ingest 时同步更新 BM25 索引** — 证据：add 方法同时写入两路索引
- [x] **delete 时同步更新 BM25 索引** — 证据：remove_by_source 方法同时删除两路索引

## 依赖

- [x] **jieba 已安装** — 证据：`pip install jieba` 成功，版本 0.42.1
- [x] **rank_bm25 已安装** — 证据：`pip install rank-bm25` 成功，版本 0.2.2
- [x] **requirements.txt 包含新依赖** — 证据：已添加 jieba>=0.42.1 和 rank-bm25>=0.2.2

## 降级行为

- [x] **向量检索失败时降级到 BM25** — 证据：HybridRetriever.search_with_embedding 中 try-except 处理
- [x] **BM25 失败时降级到向量检索** — 证据：HybridRetriever.search_with_embedding 中 try-except 处理
- [x] **两方都失败时返回空列表** — 证据：索引全空时返回空列表，不抛异常

## 端到端场景

- [ ] **场景 1：精确关键词查询** — 需要入库实际文档后验证
- [ ] **场景 2：语义查询** — 需要入库实际文档后验证
- [ ] **场景 3：入库+查询全流程** — 需要入库实际文档后验证
- [ ] **场景 4：配置生效** — 需要修改配置后验证
