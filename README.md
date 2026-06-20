# Knowledge-RAG

基于 RAG（Retrieval-Augmented Generation，检索增强生成）的智能知识库问答系统。支持多格式文档导入、混合检索、ReAct 多轮推理、SSE 流式输出，内置 Web 界面和 CLI 交互。

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi)
![License](https://img.shields.io/badge/License-MIT-green)

## 功能特点

- **多格式文档支持**：DOCX、PDF、Markdown、TXT
- **混合检索引擎**：向量语义检索 + BM25 关键词检索 + RRF 融合 + Reranker 重排序
- **ReAct 推理引擎**：支持多轮工具调用，智能判断是否需要联网搜索
- **流式输出**：SSE 实时流式返回回答内容
- **增量入库**：基于 MD5 的增量更新，自动跳过未修改文件
- **Web 界面**：内置前端页面，支持可视化操作
- **CLI 交互**：命令行 REPL 模式，支持多种内置命令

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户接口层                                 │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│   │  Web 界面    │  │  CLI REPL   │  │  REST API   │            │
│   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘            │
└──────────┼────────────────┼────────────────┼────────────────────┘
           │                │                │
           ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      ReAct 推理引擎                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  快速路径判断：检索分数 >= 阈值 → 直接 RAG 生成            │   │
│  │  ReAct 循环：思考 → 工具调用 → 观察 → 重复                │   │
│  └─────────────────────────────────────────────────────────┘   │
│                           │                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ 知识查询  │  │ 联网搜索  │  │ 文件管理  │  │ 系统信息  │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      RAG Pipeline                                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    混合检索器                              │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │   │
│  │  │ 向量检索  │  │ BM25     │  │ RRF 融合  │  │Reranker│  │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └────────┘  │   │
│  └─────────────────────────────────────────────────────────┘   │
│                           │                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                    │
│  │ Embedding │  │ Faiss    │  │ BM25索引  │                    │
│  └──────────┘  └──────────┘  └──────────┘                    │
└─────────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      文档处理层                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ DOCX解析  │  │ PDF解析   │  │ MD解析    │  │ TXT解析  │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
│                           │                                     │
│                    ┌──────────┐                                 │
│                    │ 文本分块  │                                 │
│                    └──────────┘                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 核心流程详解

### 1. 文档入库流程

```
文档文件 → 文档解析 → 文本清洗 → 递归切分 → 校验过滤 → 向量化 → 索引入库
         │          │          │          │          │         │
         │          │          │          │          │         └─ Faiss 向量索引 + BM25 关键词索引
         │          │          │          │          └─ BGE-small-zh embedding 模型
         │          │          │          └─ 过滤空块、碎片、噪声
         │          │          └─ RecursiveCharacterTextSplitter 递归切分
         │          └─ 去除页眉页脚、乱码、多余空白
         └─ 支持 DOCX、PDF、Markdown、TXT
```

**详细步骤**：

1. **文档解析**（`src/parsers/`）
   - `DocxParser`：使用 python-docx 解析 Word 文档
   - `PDFParser`：使用 PyPDF2 解析 PDF 文件
   - `MarkdownParser`：解析 Markdown 格式
   - `TXTParser`：解析纯文本文件
   - 提取文本内容和元数据（文件名、路径等）

2. **文本清洗**（`src/cleaner.py`）
   - 去除多余空白行（连续换行压缩为双换行）
   - 去除行首尾空白
   - 去除页眉页脚（如 "第X页"、"Page X"）
   - 去除乱码/控制字符（保留中文、英文、数字、常用标点）
   - 去除连续重复空格

3. **递归切分**（`src/chunker/text.py`）
   - 使用 LangChain 的 `RecursiveCharacterTextSplitter`
   - 配置项：`chunk_size`（块大小，默认 800 字符）、`chunk_overlap`（重叠长度，默认 150 字符）
   - 分隔符优先级：`\n\n` → `\n` → `。` → `！` → `？` → `.` → `!` → `?` → `；` → `;` → ` `
   - 递归尝试切分，直到块大小符合要求，保持语义完整性

4. **校验过滤**
   - 过滤空块
   - 过滤小于 50 字符的碎片
   - 过滤噪声片段（纯标点、纯数字序号、有效字符不足 20%）

5. **向量化**（`src/embedding/`）
   - 本地模型：BGE-small-zh-v1.5（默认）
   - OpenAI 接口：支持 OpenAI 兼容的 embedding API
   - 批量处理，支持 GPU 加速

6. **索引入库**（`src/retriever/hybrid.py`）
   - 写入 Faiss 向量索引（支持持久化）
   - 写入 BM25 关键词索引（jieba 分词）
   - 更新 Manifest 记录（MD5、块数、时间戳）

7. **增量更新**（`src/manager/store_manager.py`）
   - 计算文件 MD5
   - 与 Manifest 中记录对比
   - 未修改则跳过，已修改则删除旧数据后重新入库

### 2. 查询问答流程

```
用户问题 → 查询向量化 → 混合检索 → 构建 Prompt → LLM 生成 → 流式输出
           │            │            │             │
           │            │            │             └─ OpenAI 兼容 API
           │            │            └─ System Prompt + Contexts + Question
           │            └─ 向量检索 + BM25 → RRF 融合 → Reranker 重排序
           └─ BGE embedding
```

**详细步骤**：

1. **查询向量化**
   - 使用与文档相同的 embedding 模型将问题转为向量

2. **混合检索**（`src/retriever/hybrid.py`）
   - **向量检索**：Faiss 近似最近邻搜索，返回语义相似的文档块
   - **BM25 检索**：关键词匹配，返回词频相关的文档块
   - **RRF 融合**：Reciprocal Rank Fusion，合并两路结果
   - **Reranker 重排序**：Cross-encoder 模型精排，提高相关性

3. **快速路径判断**
   - 如果最高检索分数 >= `fast_path_threshold`（默认 0.7）
   - 直接走 RAG 生成，跳过 ReAct 循环

4. **Prompt 构建**（`src/prompt/builder.py`）
   - System Prompt：角色定义 + 检索到的上下文
   - User Message：用户问题
   - 支持对话历史插入

5. **LLM 生成**（`src/generator/llm.py`）
   - 支持 OpenAI 兼容 API（如 DeepSeek、Moonshot、本地 Ollama）
   - 流式输出（SSE）
   - 支持 Function Calling

### 3. ReAct 推理流程

```
用户问题 → LLM 思考 → 判断是否需要工具
                         │
           ┌─────────────┴─────────────┐
           │                           │
           ▼                           ▼
      不需要工具                    需要工具
           │                           │
           ▼                           ▼
      直接回答                    执行工具调用
                                      │
                                      ▼
                                 获取结果
                                      │
                                      ▼
                                 继续思考...
                                 (最多 N 轮)
```

**可用工具**：

| 工具 | 说明 |
|------|------|
| `knowledge_query` | 查询本地知识库 |
| `web_search` | 联网搜索（Tavily API） |
| `knowledge_save` | 保存问答到知识库 |
| `knowledge_ingest` | 入库文档文件 |
| `knowledge_delete` | 删除已入库文件 |
| `knowledge_list` | 列出已入库文件 |
| `knowledge_stats` | 查看统计信息 |
| `system_info` | 获取系统信息 |

**事件类型**（`src/pipeline/react.py`）：

```python
class ReActEventType(Enum):
    THOUGHT = "thought"      # 思考过程
    TOOL_CALL = "tool_call"  # 工具调用
    TOOL_RESULT = "tool_result"  # 工具结果
    ANSWER = "answer"        # 最终回答
    ERROR = "error"          # 错误
    DONE = "done"            # 完成
```

## 快速开始

### 环境要求

- Python 3.10+
- Windows / Linux / macOS
- 推荐 8GB+ 内存（用于加载 embedding 模型）

### 安装

```bash
# 1. 克隆项目
git clone https://github.com/Yyj2005734/rag-knowledge-assistant.git
cd rag-knowledge-assistant

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt
```

### 首次运行

```bash
# 启动 API 服务
python -m src.api

# 首次运行会自动下载 embedding 模型（约 100MB）
# 访问 http://localhost:8000 使用 Web 界面
# 访问 http://localhost:8000/docs 查看 API 文档
```

## 使用方式

### 方式一：Web 界面

```bash
python -m src.api
# 打开浏览器访问 http://localhost:8000
```

### 方式二：CLI 交互模式

```bash
python -m src
```

**交互命令**：

| 命令 | 说明 | 示例 |
|------|------|------|
| `/clear` | 清空对话历史 | `/clear` |
| `/sources` | 列出已入库文件 | `/sources` |
| `/refs` | 显示引用来源 | `/refs` |
| `/stats` | 查看统计信息 | `/stats` |
| `/save` | 保存问答到知识库 | `/save` |
| `/help` | 显示帮助 | `/help` |
| `/quit` | 退出 | `/quit` |

## 配置说明

1. 复制配置示例文件：

```bash
cp config/config.example.yaml config/default.yaml
```

2. 编辑 `config/default.yaml`，修改以下关键配置：

| 配置项 | 说明 | 必填 |
|--------|------|------|
| `llm.base_url` | LLM API 地址（OpenAI 兼容） | ✅ |
| `llm.model` | 模型名称 | ✅ |
| `llm.api_key` | API 密钥 | ✅ |
| `embedding.provider` | `local` 或 `openai` | 否（默认 local） |
| `embedding.device` | `cpu` 或 `cuda` | 否（默认 cpu） |
| `tavily.api_key` | Tavily 搜索密钥（联网搜索） | 否 |

**支持的 LLM 服务**：

- OpenAI：`https://api.openai.com/v1`
- DeepSeek：`https://api.deepseek.com/v1`
- Moonshot：`https://api.moonshot.cn/v1`
- 通义千问：`https://dashscope.aliyuncs.com/compatible-mode/v1`
- 本地 Ollama：`http://localhost:11434/v1`

完整配置项请参考 [config/config.example.yaml](config/config.example.yaml)

## 项目结构

```
rag-knowledge-assistant/
├── config/
│   ├── config.example.yaml   # 配置示例（复制后重命名为 default.yaml）
│   └── default.yaml          # 实际配置（.gitignore 忽略）
├── documents/                 # 示例文档
├── models/                    # 本地模型目录
│   ├── bge-small-zh-v1.5/    # Embedding 模型
│   └── bge-reranker-base/    # Reranker 模型
├── src/
│   ├── api/                   # FastAPI 后端
│   │   ├── app.py            # 应用入口
│   │   ├── routes.py         # 路由定义
│   │   ├── models.py         # 数据模型
│   │   ├── engine_adapter.py # 引擎适配器
│   │   └── static/           # 前端静态文件
│   ├── pipeline/              # 处理管线
│   │   ├── rag.py            # RAG Pipeline
│   │   └── react.py          # ReAct 引擎
│   ├── retriever/             # 检索模块
│   │   ├── hybrid.py         # 混合检索器
│   │   ├── bm25.py           # BM25 检索
│   │   ├── reranker.py       # Reranker 重排序
│   │   └── fusion.py         # RRF 融合
│   ├── embedding/             # 向量化模块
│   │   ├── base.py           # 基类
│   │   ├── local.py          # 本地模型
│   │   └── factory.py        # 工厂类
│   ├── vectorstore/           # 向量存储
│   │   ├── base.py           # 基类
│   │   └── faiss_store.py    # Faiss 实现
│   ├── generator/             # LLM 生成器
│   │   └── llm.py            # OpenAI 兼容接口
│   ├── chunker/               # 文本分块
│   │   └── text.py           # 智能分块
│   ├── parsers/               # 文档解析
│   │   ├── docx.py           # Word 解析
│   │   ├── pdf.py            # PDF 解析
│   │   ├── md.py             # Markdown 解析
│   │   └── base.py           # 基类
│   ├── tools/                 # 工具集
│   │   ├── knowledge_query.py
│   │   ├── web_search.py
│   │   └── ...
│   ├── config/
│   │   └── loader.py         # 配置加载
│   ├── manager/
│   │   └── store_manager.py  # 存储管理器
│   ├── manifest.py            # 增量更新记录
│   ├── cli.py                 # CLI 交互器
│   └── __main__.py           # CLI 入口
├── tests/                     # 测试文件
│   └── test_api.py
├── requirements.txt           # 依赖列表
└── README.md
```

## 测试

```bash
# 运行所有测试
python -m pytest tests/ -v

# 运行 API 测试
python -m pytest tests/test_api.py -v
```

## 常见问题

**Q: 首次运行很慢？**

A: 首次运行需要下载 embedding 模型（约 100MB），后续运行会从本地加载。

**Q: 如何使用 GPU 加速？**

A: 修改 `config/default.yaml` 中 `embedding.device: "cuda"`，并安装 CUDA 版本的 PyTorch。

**Q: 如何更换 LLM 模型？**

A: 修改 `config/default.yaml` 中 `llm` 配置，支持任何 OpenAI 兼容 API（如 DeepSeek、Moonshot、Ollama 等）。

**Q: 文档入库后没有更新？**

A: 系统使用 MD5 增量更新，只有文件内容变化时才会重新入库。如需强制更新，可删除 `.rag/manifest.json` 后重新入库。

## License

MIT License
