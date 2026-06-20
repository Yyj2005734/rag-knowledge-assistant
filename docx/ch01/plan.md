# 知识问答系统 - 文档解析与分块模块 Plan

## 架构概览

系统采用分层模块化架构，分为四个核心层：

```
┌─────────────────────────────────────────────────────────┐
│                    验证脚本层 (scripts/)                  │
│                      verify.py                          │
├─────────────────────────────────────────────────────────┤
│                    配置管理层 (config/)                   │
│                    loader.py + default.yaml             │
├─────────────────────────────────────────────────────────┤
│                    处理层 (src/)                         │
│         ┌──────────────┴──────────────┐                │
│         │                             │                │
│    parsers/                       chunker/              │
│    ├── base.py                    └── text.py          │
│    ├── docx.py                                          │
│    └── pdf.py                                           │
└─────────────────────────────────────────────────────────┘
```

- **parsers/**: 文档解析层，负责读取不同格式文件并提取文本
- **chunker/**: 文本分块层，负责将长文本切分为结构化块
- **config/**: 配置管理层，负责加载和提供配置参数
- **scripts/**: 验证脚本层，用于功能校验

## 核心数据结构

### DocumentMeta

```python
@dataclass
class DocumentMeta:
    filename: str       # 文件名，如 "项目流程.docx"
    filepath: str       # 文件完整路径
    suffix: str         # 文件后缀，如 ".docx"
```

### TextBlock

```python
@dataclass
class TextBlock:
    content: str        # 文本块内容
    metadata: DocumentMeta  # 关联的文档元数据
    chunk_index: int    # 块序号，从 0 开始
    start_pos: int      # 原文起始位置
    end_pos: int        # 原文结束位置
```

### ParseResult

```python
@dataclass
class ParseResult:
    text: str           # 完整文本内容
    metadata: DocumentMeta  # 文档元数据
```

### ChunkConfig

```python
@dataclass
class ChunkConfig:
    chunk_size: int     # 单块大小，默认 800
    chunk_overlap: int  # 块重叠长度，默认 200
    separators: list    # 分隔符优先级列表
```

## 模块设计

### parsers/base.py - 解析器基类

**职责：** 定义解析器接口，提供公共方法

**对外接口：**
```python
class BaseParser(ABC):
    @abstractmethod
    def parse(self, filepath: str) -> ParseResult: ...
    
    @abstractmethod
    def supported_suffix(self) -> list[str]: ...
```

**依赖：** 无

---

### parsers/docx.py - DOCX 解析器

**职责：** 解析 DOCX 文件，提取文本内容

**对外接口：**
```python
class DocxParser(BaseParser):
    def parse(self, filepath: str) -> ParseResult
    def supported_suffix(self) -> list[str]  # [".docx"]
```

**依赖：** python-docx, base.py, metadata extractor

---

### parsers/pdf.py - PDF 解析器

**职责：** 解析 PDF 文件，提取文本内容

**对外接口：**
```python
class PdfParser(BaseParser):
    def parse(self, filepath: str) -> ParseResult
    def supported_suffix(self) -> list[str]  # [".pdf"]
```

**依赖：** PyPDF2, base.py, metadata extractor

---

### chunker/text.py - 文本分块器

**职责：** 将长文本按配置规则切分为结构化块

**对外接口：**
```python
class TextChunker:
    def __init__(self, config: ChunkConfig): ...
    def chunk(self, result: ParseResult) -> list[TextBlock]: ...
```

**依赖：** ChunkConfig, TextBlock, ParseResult

---

### metadata/extractor.py - 元数据提取器

**职责：** 从文件路径提取元数据

**对外接口：**
```python
class MetadataExtractor:
    @staticmethod
    def extract(filepath: str) -> DocumentMeta: ...
```

**依赖：** DocumentMeta

---

### config/loader.py - 配置加载器

**职责：** 加载和提供配置参数

**对外接口：**
```python
class ConfigLoader:
    def __init__(self, config_path: str = None): ...
    def get_chunk_config(self) -> ChunkConfig: ...
```

**依赖：** ChunkConfig, YAML

---

### ParserFactory - 解析器工厂

**职责：** 根据文件后缀选择合适的解析器

**对外接口：**
```python
class ParserFactory:
    @staticmethod
    def get_parser(suffix: str) -> BaseParser: ...
    
    @staticmethod
    def supported_suffixes() -> list[str]: ...
```

**依赖：** BaseParser, DocxParser, PdfParser

## 模块交互

```
                    ┌─────────────────┐
                    │   verify.py     │
                    │  (验证脚本)      │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  ConfigLoader   │
                    │  (加载配置)      │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
     ┌────────▼────────┐    │    ┌─────────▼────────┐
     │ MetadataExtractor   │    │    TextChunker   │
     │  (提取元数据)    │    │    │    (分块)        │
     └────────┬────────┘    │    └─────────▲────────┘
              │              │              │
              │    ┌─────────▼────────┐    │
              │    │  ParserFactory   │    │
              │    │  (选择解析器)     │    │
              │    └─────────┬────────┘    │
              │              │              │
     ┌────────▼──────────────▼──────────────┐
     │         Parser (Docx/Pdf)            │
     │         (解析文档)                    │
     └──────────────────────────────────────┘
```

**调用流程：**
1. verify.py 读取配置，创建 ConfigLoader
2. verify.py 创建 MetadataExtractor 和 ParserFactory
3. ParserFactory 根据文件后缀选择 Parser
4. Parser 调用 MetadataExtractor 提取元数据
5. Parser 解析文档，返回 ParseResult
6. TextChunker 接收 ParseResult，切分为 TextBlock 列表
7. verify.py 输出结果

## 文件组织

```
knowledge_rag/
├── src/
│   ├── __init__.py
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── base.py           # BaseParser 抽象基类
│   │   ├── docx.py           # DocxParser 实现
│   │   └── pdf.py            # PdfParser 实现
│   ├── chunker/
│   │   ├── __init__.py
│   │   └── text.py           # TextChunker 实现
│   ├── metadata/
│   │   ├── __init__.py
│   │   └── extractor.py      # MetadataExtractor 实现
│   └── config/
│       ├── __init__.py
│       └── loader.py         # ConfigLoader 实现
├── config/
│   └── default.yaml          # 默认配置文件
├── scripts/
│   └── verify.py             # 验证脚本
├── tests/                    # 测试文档目录
│   ├── sample.docx           # 测试用 DOCX 文件
│   └── sample.pdf            # 测试用 PDF 文件
├── docx/
│   ├── ch01/                 # 第一步：文档解析与分块
│   │   ├── spec.md
│   │   ├── plan.md
│   │   ├── task.md
│   │   └── checklist.md
│   └── 项目流程.docx         # 用户计划文档
├── requirements.txt          # Python 依赖
└── CLAUDE.md                 # 项目规范
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| 编程语言 | Python 3.11 | 用户指定，生态丰富 |
| DOCX 解析库 | python-docx | 成熟稳定，支持段落和表格 |
| PDF 解析库 | PyPDF2 | 纯 Python 实现，无需系统依赖 |
| 配置格式 | YAML | 支持注释，可读性好 |
| 配置加载 | PyYAML | Python 标准选择 |
| 依赖管理 | pip + requirements.txt | 用户指定 |
| 代码结构 | 模块化分层 | 便于扩展和测试 |
| 数据类 | @dataclass | Python 3.7+ 原生支持，简洁 |
| 解析器设计 | 工厂模式 | 便于添加新格式 |
