# 知识问答系统 - Embedding 向量化与向量存储模块 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **BaseEmbedding 接口已定义**
  - 验证：`python -c "from src.embedding.base import BaseEmbedding; print('OK')"`

- [ ] **LocalEmbedding 已实现**
  - 验证：`python -c "from src.embedding.local import LocalEmbedding; print('OK')"`

- [ ] **EmbeddingFactory 已实现**
  - 验证：`python -c "from src.embedding.factory import EmbeddingFactory; print('OK')"`

- [ ] **BaseVectorStore 接口已定义**
  - 验证：`python -c "from src.vectorstore.base import BaseVectorStore; print('OK')"`

- [ ] **ChromaVectorStore 已实现**
  - 验证：`python -c "from src.vectorstore.chroma import ChromaVectorStore; print('OK')"`

- [ ] **StoreManager 已实现**
  - 验证：`python -c "from src.manager.store_manager import StoreManager; print('OK')"`

- [ ] **配置扩展完成**
  - 验证：`python -c "from src.config.loader import ConfigLoader; c = ConfigLoader(); print(c.get_embedding_config())"`

## 功能验证

- [ ] **Embedding 向量化正常**
  - 验证：运行验证脚本，传入测试文本，能生成向量
  - 预期：输出向量维度信息

- [ ] **ChromaDB 入库成功**
  - 验证：运行入库命令，观察 .rag/chroma 目录
  - 预期：目录存在且有数据

- [ ] **向量检索正确**
  - 验证：运行检索命令，输入查询文本
  - 预期：返回 Top-K 相似文本块，结果按相似度排序

- [ ] **元数据过滤生效**
  - 验证：使用 filter_metadata 参数进行检索
  - 预期：结果只包含匹配的文档

- [ ] **按来源删除成功**
  - 验证：调用 delete_file 后查看文件列表
  - 预期：指定文件不再出现在列表中

- [ ] **列出已入库文件正常**
  - 验证：调用 list_files 方法
  - 预期：返回所有已入库的文件路径

## 编译与测试

- [ ] **新依赖可安装**
  - 验证：`pip install -r requirements.txt`
  - 预期：安装成功，无报错

- [ ] **模块导入正常**
  - 验证：`python -c "from src.embedding import EmbeddingFactory; from src.vectorstore import ChromaVectorStore; from src.manager import StoreManager; print('All imports OK')"`
  - 预期：导入成功

## 端到端场景

- [ ] **场景 1：完整入库流程**
  - 操作：`python scripts/verify.py ingest docx/项目流程.docx`
  - 预期结果：
    1. 显示解析进度
    2. 显示分块数量
    3. 显示入库成功
    4. .rag/chroma 目录存在

- [ ] **场景 2：检索测试**
  - 操作：`python scripts/verify.py query "项目流程"`
  - 预期结果：
    1. 返回相关文本块
    2. 显示相似度分数
    3. 结果按相关性排序

- [ ] **场景 3：配置参数验证**
  - 操作：
    1. 修改 config/default.yaml 中 embedding.batch_size 为 16
    2. 重新运行入库命令
  - 预期结果：入库正常，batch_size 生效
