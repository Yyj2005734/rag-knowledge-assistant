# 知识问答系统 - 文档解析与分块模块 Tasks

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `requirements.txt` | Python 依赖声明 |
| 新建 | `src/__init__.py` | 包初始化 |
| 新建 | `src/parsers/__init__.py` | 解析器包初始化 |
| 新建 | `src/parsers/base.py` | BaseParser 抽象基类 |
| 新建 | `src/metadata/__init__.py` | 元数据包初始化 |
| 新建 | `src/metadata/extractor.py` | MetadataExtractor 实现 |
| 新建 | `src/parsers/docx.py` | DocxParser 实现 |
| 新建 | `src/parsers/pdf.py` | PdfParser 实现 |
| 新建 | `src/chunker/__init__.py` | 分块器包初始化 |
| 新建 | `src/chunker/text.py` | TextChunker 实现 |
| 新建 | `src/config/__init__.py` | 配置包初始化 |
| 新建 | `src/config/loader.py` | ConfigLoader 实现 |
| 新建 | `config/default.yaml` | 默认配置文件 |
| 新建 | `scripts/verify.py` | 验证脚本 |

---

## T1: 初始化项目

**文件：** `requirements.txt`, `src/__init__.py`
**依赖：** 无
**步骤：**
1. 创建 requirements.txt，添加以下依赖：
   - python-docx>=0.8.11
   - PyPDF2>=3.0.0
   - PyYAML>=6.0
2. 创建 src/__init__.py，添加模块级 docstring

**验证：** `cat requirements.txt` 显示依赖列表

---

## T2: 定义元数据提取器

**文件：** `src/metadata/__init__.py`, `src/metadata/extractor.py`
**依赖：** 无
**步骤：**
1. 创建 src/metadata/__init__.py
2. 在 src/metadata/extractor.py 中定义 DocumentMeta 数据类
3. 实现 MetadataExtractor 类，包含 extract 静态方法
4. extract 方法从文件路径提取 filename、filepath、suffix

**验证：** `python -c "from src.metadata.extractor import MetadataExtractor; print(MetadataExtractor.extract('test.docx'))"` 输出包含正确字段

---

## T3: 定义解析器基类

**文件：** `src/parsers/__init__.py`, `src/parsers/base.py`
**依赖：** T2
**步骤：**
1. 创建 src/parsers/__init__.py
2. 在 src/parsers/base.py 中定义 ParseResult 数据类
3. 定义 BaseParser 抽象基类，包含 parse 和 supported_suffix 抽象方法

**验证：** `python -c "from src.parsers.base import BaseParser, ParseResult"` 导入成功

---

## T4: 实现 DOCX 解析器

**文件：** `src/parsers/docx.py`
**依赖：** T2, T3
**步骤：**
1. 在 src/parsers/docx.py 中实现 DocxParser 类
2. 继承 BaseParser，实现 parse 方法
3. 使用 python-docx 读取段落和表格内容
4. 拼接为完整文本，返回 ParseResult

**验证：** `python -c "from src.parsers.docx import DocxParser; print(DocxParser().supported_suffix())"` 输出 `['.docx']`

---

## T5: 实现 PDF 解析器

**文件：** `src/parsers/pdf.py`
**依赖：** T2, T3
**步骤：**
1. 在 src/parsers/pdf.py 中实现 PdfParser 类
2. 继承 BaseParser，实现 parse 方法
3. 使用 PyPDF2 逐页读取文本内容
4. 处理编码问题，拼接为完整文本，返回 ParseResult

**验证：** `python -c "from src.parsers.pdf import PdfParser; print(PdfParser().supported_suffix())"` 输出 `['.pdf']`

---

## T6: 实现解析器工厂

**文件：** `src/parsers/__init__.py`
**依赖：** T4, T5
**步骤：**
1. 在 src/parsers/__init__.py 中定义 ParserFactory 类
2. 实现 get_parser 静态方法，根据后缀返回对应解析器
3. 实现 supported_suffixes 静态方法，返回所有支持的后缀

**验证：** `python -c "from src.parsers import ParserFactory; print(ParserFactory.supported_suffixes())"` 输出 `['.docx', '.pdf']`

---

## T7: 定义配置数据结构

**文件：** `src/config/__init__.py`, `config/default.yaml`
**依赖：** 无
**步骤：**
1. 创建 src/config/__init__.py
2. 在 src/config/loader.py 中定义 ChunkConfig 数据类
3. 创建 config/default.yaml，包含默认配置：
   - chunk_size: 800
   - chunk_overlap: 200
   - separators: ["\n\n", "\n", "。", "！", "？", ".", "!", "?", " "]

**验证：** `cat config/default.yaml` 显示配置内容

---

## T8: 实现配置加载器

**文件：** `src/config/loader.py`
**依赖：** T7
**步骤：**
1. 实现 ConfigLoader 类
2. 支持指定配置文件路径，默认使用 config/default.yaml
3. 实现 get_chunk_config 方法返回 ChunkConfig

**验证：** `python -c "from src.config.loader import ConfigLoader; c = ConfigLoader(); print(c.get_chunk_config())"` 输出 ChunkConfig 对象

---

## T9: 实现文本分块器

**文件：** `src/chunker/__init__.py`, `src/chunker/text.py`
**依赖：** T2, T3, T7
**步骤：**
1. 创建 src/chunker/__init__.py
2. 在 src/chunker/text.py 中定义 TextBlock 数据类
3. 实现 TextChunker 类，包含 chunk 方法
4. 按 separators 优先级分割文本
5. 处理块大小和重叠逻辑
6. 为每个块绑定元数据和序号

**验证：** `python -c "from src.chunker.text import TextChunker; print('OK')"` 导入成功

---

## T10: 创建验证脚本

**文件：** `scripts/verify.py`
**依赖：** T1-T9
**步骤：**
1. 创建 scripts/verify.py
2. 解析命令行参数（文件路径）
3. 加载配置
4. 使用 ParserFactory 获取解析器
5. 解析文档，打印完整文本
6. 使用 TextChunker 分块，打印前 5 个块

**验证：** `python scripts/verify.py docx/项目流程.docx` 输出解析结果和文本块

---

## 执行顺序

```
T1 ─┬─→ T2 ─┬─→ T4 ─┐
    │        │       │
    │        └─→ T5 ─┼─→ T6 ─┐
    │                │       │
    └─→ T3 ──────────┘       │
                            │
T7 ─→ T8 ─────────────────┬─┤
                          │ │
T9 ───────────────────────┤ │
                          │ │
                          ▼ │
                      T10 ←─┘
```

**关键路径：** T1 → T2 → T3 → T4/T5 → T6 → T10
**可并行：** T2 和 T7 可并行，T4 和 T5 可并行
