"""混合检索系统测试"""

import os
import sys

# 添加项目根目录到路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.config.loader import BM25Config, ConfigLoader, HybridConfig, RerankerConfig
from src.metadata.extractor import DocumentMeta
from src.retriever.bm25 import BM25Retriever
from src.retriever.fusion import RRFFusion
from src.retriever.reranker import CrossEncoderReranker
from src.retriever.tokenizer import JiebaTokenizer
from src.vectorstore.base import SearchResult


def test_tokenizer():
    """测试分词器"""
    print("=" * 50)
    print("测试 1: JiebaTokenizer")
    print("=" * 50)

    tokenizer = JiebaTokenizer()

    # 测试中文分词
    tokens = tokenizer.tokenize("ISO 9001认证流程")
    print(f"输入: 'ISO 9001认证流程'")
    print(f"分词结果: {tokens}")
    assert len(tokens) > 0, "分词结果不应为空"
    assert "ISO" in tokens, "应包含 'ISO'"
    assert "9001" in tokens, "应包含 '9001'"
    print("[PASS] 中文分词正确")

    # 测试空输入
    assert tokenizer.tokenize("") == [], "空输入应返回空列表"
    assert tokenizer.tokenize("   ") == [], "纯空格应返回空列表"
    print("[PASS] 空输入处理正确")

    print()


def test_bm25_retriever():
    """测试 BM25 检索器"""
    print("=" * 50)
    print("测试 2: BM25Retriever")
    print("=" * 50)

    retriever = BM25Retriever()

    # 构建索引
    texts = [
        "向量检索是RAG系统的核心技术",
        "BM25关键词检索基于词频统计",
        "混合检索结合了向量和关键词两种方式",
        "Reranker使用交叉编码器重排序",
    ]
    retriever.build_index(texts)
    print(f"构建索引: {len(texts)} 个文档块")
    print(f"索引数量: {retriever.count()}")
    assert retriever.count() == 4, "索引数量应为4"
    print("[PASS] 索引构建正确")

    # 检索测试
    results = retriever.search("BM25", top_k=2)
    print(f"\n查询: 'BM25'")
    print(f"结果数量: {len(results)}")
    if results:
        print(f"Top-1: {results[0].content[:30]}... (分数: {results[0].score:.4f})")
        assert "BM25" in results[0].content, "Top-1 应包含 'BM25'"
    print("[PASS] BM25 检索正确")

    # 追加测试
    new_texts = ["RAG系统需要高效的检索策略"]
    retriever.add_texts(new_texts)
    print(f"\n追加 {len(new_texts)} 个文档块后，索引数量: {retriever.count()}")
    assert retriever.count() == 5, "索引数量应为5"
    print("[PASS] 追加文档正确")

    # 删除测试
    removed = retriever.remove_by_ids([0])
    print(f"\n删除 1 个文档块后，索引数量: {retriever.count()}")
    assert retriever.count() == 4, "索引数量应为4"
    assert removed == 1, "应删除1个"
    print("[PASS] 删除文档正确")

    print()


def test_rrf_fusion():
    """测试 RRF 融合"""
    print("=" * 50)
    print("测试 3: RRFFusion")
    print("=" * 50)

    fusion = RRFFusion(vector_weight=0.5, bm25_weight=0.5)

    meta = DocumentMeta("test.txt", "/test.txt", ".txt")

    # 两路检索结果，有重叠
    vector_results = [
        SearchResult("文档A内容", meta, 0, 0.9),
        SearchResult("文档B内容", meta, 1, 0.8),
        SearchResult("文档C内容", meta, 2, 0.7),
    ]
    bm25_results = [
        SearchResult("文档B内容", meta, 1, 5.0),  # BM25 分数较高
        SearchResult("文档D内容", meta, 3, 3.0),
    ]

    print("向量检索结果: [文档A, 文档B, 文档C]")
    print("BM25检索结果: [文档B, 文档D]")

    fused = fusion.fuse([vector_results, bm25_results], k=60)
    print(f"\n融合后结果数量: {len(fused)}")
    print("融合排序:")
    for i, r in enumerate(fused):
        print(f"  {i+1}. {r.content} (RRF分数: {r.score:.6f})")

    # 文档B同时被两路命中，应排在最前面
    assert fused[0].content == "文档B内容", "文档B应排在最前面（两路都命中）"
    print("[PASS] RRF 融合正确：两路都命中的文档排名最前")

    print()


def test_reranker():
    """测试 Reranker（仅验证懒加载）"""
    print("=" * 50)
    print("测试 4: CrossEncoderReranker（懒加载）")
    print("=" * 50)

    reranker = CrossEncoderReranker("BAAI/bge-reranker-base")
    print(f"模型名称: {reranker._model_name}")
    print(f"模型已加载: {reranker._model is not None}")
    assert reranker._model is None, "初始状态不应加载模型"
    print("[PASS] 懒加载验证通过")

    print()


def test_config():
    """测试配置加载"""
    print("=" * 50)
    print("测试 5: 配置加载")
    print("=" * 50)

    loader = ConfigLoader()

    bm25_config = loader.get_bm25_config()
    print(f"BM25Config: {bm25_config}")
    assert isinstance(bm25_config, BM25Config), "应返回 BM25Config"
    print("[PASS] BM25Config 正确")

    reranker_config = loader.get_reranker_config()
    print(f"RerankerConfig: {reranker_config}")
    assert isinstance(reranker_config, RerankerConfig), "应返回 RerankerConfig"
    print("[PASS] RerankerConfig 正确")

    hybrid_config = loader.get_hybrid_config()
    print(f"HybridConfig: {hybrid_config}")
    assert isinstance(hybrid_config, HybridConfig), "应返回 HybridConfig"
    print("[PASS] HybridConfig 正确")

    print()


def test_store_manager_integration():
    """测试 StoreManager 集成"""
    print("=" * 50)
    print("测试 6: StoreManager 集成")
    print("=" * 50)

    from src.manager.store_manager import StoreManager
    import inspect

    sig = inspect.signature(StoreManager.query)
    print(f"StoreManager.query 签名: {sig}")

    # 验证签名不变
    params = list(sig.parameters.keys())
    assert "question" in params, "应包含 question 参数"
    assert "top_k" in params, "应包含 top_k 参数"
    assert "filter_metadata" in params, "应包含 filter_metadata 参数"
    print("[PASS] StoreManager.query 签名不变")

    print()


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("混合检索系统测试")
    print("=" * 60 + "\n")

    test_tokenizer()
    test_bm25_retriever()
    test_rrf_fusion()
    test_reranker()
    test_config()
    test_store_manager_integration()

    print("=" * 60)
    print("所有测试通过 [PASS]")
    print("=" * 60)


if __name__ == "__main__":
    main()
