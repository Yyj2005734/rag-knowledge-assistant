# 知识问答系统 - 文档解析与分块模块 Checklist

> 每一项通过运行代码或观察行为来验证，聚焦系统行为。

## 实现完整性

- [ ] **BaseParser 接口已定义**
  - 验证：`python -c "from src.parsers.base import BaseParser; print('OK')"`

- [ ] **MetadataExtractor 已实现**
  - 验证：`python -c "from src.metadata.extractor import MetadataExtractor; m = MetadataExtractor.extract('test.docx'); print(m.filename, m.suffix)"`

- [ ] **DocxParser 已实现**
  - 验证：`python -c "from src.parsers.docx import DocxParser; print(DocxParser().supported_suffix())"`

- [ ] **PdfParser 已实现**
  - 验证：`python -c "from src.parsers.pdf import PdfParser; print(PdfParser().supported_suffix())"`

- [ ] **ParserFactory 已实现**
  - 验证：`python -c "from src.parsers import ParserFactory; print(ParserFactory.supported_suffixes())"`

- [ ] **ConfigLoader 已实现**
  - 验证：`python -c "from src.config.loader import ConfigLoader; c = ConfigLoader(); print(c.get_chunk_config())"`

- [ ] **TextChunker 已实现**
  - 验证：`python -c "from src.chunker.text import TextChunker; print('OK')"`

## 功能验证

- [ ] **DOCX 解析功能正常**
  - 验证：`python scripts/verify.py docx/项目流程.docx`
  - 预期：输出完整文本内容，无报错

- [ ] **元数据提取正确**
  - 验证：观察 DOCX 解析输出，包含 filename、filepath、suffix
  - 预期：filename="项目流程.docx", suffix=".docx"

- [ ] **分块可配置**
  - 验证：修改 config/default.yaml 中的 chunk_size，重新运行验证脚本
  - 预期：文本块大小随之变化

- [ ] **分块质量**
  - 验证：观察文本块输出，检查断句位置
  - 预期：优先在段落或标点处断开

- [ ] **结构化输出**
  - 验证：观察文本块输出，包含 chunk_index 和 metadata
  - 预期：每个块有正确的序号和元数据

## 编译与测试

- [ ] **项目依赖可安装**
  - 验证：`pip install -r requirements.txt`
  - 预期：安装成功，无报错

- [ ] **模块导入正常**
  - 验证：`python -c "from src.parsers import ParserFactory; from src.chunker.text import TextChunker; print('All imports OK')"`
  - 预期：导入成功

## 端到端场景

- [ ] **场景 1：完整 DOCX 处理流程**
  - 操作：`python scripts/verify.py docx/项目流程.docx`
  - 预期结果：
    1. 输出文档的完整文本内容
    2. 输出元数据信息（文件名、路径、后缀）
    3. 输出前 5 个文本块，每个块包含内容、序号、元数据

- [ ] **场景 2：PDF 文件处理**
  - 操作：准备一个测试 PDF 文件，运行 `python scripts/verify.py <pdf_file>`
  - 预期结果：
    1. 正确提取 PDF 文本内容
    2. 元数据后缀为 ".pdf"
    3. 文本块正常输出

- [ ] **场景 3：配置参数验证**
  - 操作：
    1. 修改 config/default.yaml 中 chunk_size 为 200
    2. 运行 `python scripts/verify.py docx/项目流程.docx`
  - 预期结果：文本块大小明显变小，块数量增加
