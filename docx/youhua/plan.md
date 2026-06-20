# 对话→知识沉淀功能 Plan

## 架构概览

在现有 RAG 项目基础上扩展三个能力：
1. **共享上下文层**：新建 SharedContext，解决 REPL 与工具层的信息隔离
2. **解析层**：新增 MarkdownParser，补齐文件类型支持
3. **交互层**：REPL 新增问答缓存和 `/save` 命令，KnowledgeSaveTool 新增 `last_qa` 模式

```
┌─────────────────────────────────────────────────────────────────────┐
│                            REPL                                     │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────────┐     │
│  │  _ask()      │      │ _save_last_qa()│     │  /save 命令  │     │
│  │  - 流式输出   │─────→│  - 生成文件    │     │  - 触发保存   │     │
│  │  - 缓存问答   │      │  - 调用入库    │     │              │     │
│  └──────┬───────┘      └──────────────┘     └──────────────┘     │
│         │                                                          │
│         ▼                                                          │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    SharedContext                              │   │
│  │  last_question: str                                          │   │
│  │  last_answer: str                                            │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                          │
└─────────┼──────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     KnowledgeSaveTool                               │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  mode: "last_qa"  → 从 SharedContext 取问答                  │   │
│  │  mode: "manual"   → 原有逻辑                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                          │
└─────────┼──────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      StoreManager                                   │
│  .ingest_if_changed() / .ingest_text()                             │
└─────────────────────────────────────────────────────────────────────┘
```

## 核心数据结构

### SharedContext

```python
@dataclass
class SharedContext:
    """REPL 与工具层共享的运行时上下文"""
    last_question: str = ""
    last_answer: str = ""
```

### MarkdownParser

```python
class MarkdownParser(BaseParser):
    def parse(self, filepath: Path) -> ParseResult: ...
    def supported_suffix(self) -> list[str]: ...
```

### KnowledgeSaveTool.mode 参数

```python
parameters = {
    "mode": {
        "type": "string",
        "description": "保存模式：'manual' 手动传入 content，'last_qa' 自动保存最近一轮问答",
        "enum": ["manual", "last_qa"],
        "default": "last_qa"
    }
}
```

## 模块设计

### SharedContext

**职责：** 提供 REPL 与工具层之间的共享上下文

**对外接口：**
- `last_question: str` — 最近一轮问题
- `last_answer: str` — 最近一轮回答

**依赖：** 无

### MarkdownParser

**职责：** 解析 `.md` 文件，提取文本内容和元数据

**对外接口：**
- `parse(filepath: Path) -> ParseResult`
- `supported_suffix() -> list[str]`

**依赖：**
- `BaseParser`（继承）
- `MetadataExtractor`（元数据提取）

### REPL._save_last_qa()

**职责：** 保存最近一轮问答到文件并入库

**核心流程：**
1. 从 `self._last_qa` 取出 question 和 answer
2. 生成 Markdown 内容：`# {question}\n\n{answer}`
3. 确定保存路径：`{project_root}/saved_qa/qa_{YYYYMMDD_HHMMSS}.md`
4. 写入文件
5. 调用 `store_manager.ingest_if_changed(filepath, manifest)` 入库
6. 打印保存结果

**依赖：**
- `self._last_qa`
- `self.store_manager.ingest_if_changed()`

### KnowledgeSaveTool (改造)

**职责：** 支持两种模式保存知识

**改造点：**
- 构造函数新增 `shared_context` 参数
- `execute()` 新增 `mode` 参数
- `mode="last_qa"` 时从 SharedContext 取问答并保存

**依赖：**
- `SharedContext`（新增）
- `StoreManager`（现有）

## 模块交互

### 场景 1：/save 命令触发

```
用户输入 /save
    ↓
REPL._handle_command()
    ↓
REPL._save_last_qa()
    ↓
从 self._last_qa 取问答
    ↓
生成 .md 文件 → saved_qa/
    ↓
store_manager.ingest_if_changed()
    ↓
打印保存结果
```

### 场景 2：自然语言触发

```
用户说"记住这个"
    ↓
LLM 识别意图
    ↓
调用 knowledge_save(mode="last_qa")
    ↓
从 SharedContext 取问答
    ↓
调用 store_manager.ingest_text()
    ↓
返回保存结果
```

## 文件组织

```
knowledge_rag/
├── src/
│   ├── context.py              # 新建：SharedContext 数据类
│   ├── parsers/
│   │   ├── __init__.py         # 修改：注册 MarkdownParser
│   │   ├── base.py
│   │   ├── docx.py
│   │   ├── pdf.py
│   │   └── md.py               # 新建：MarkdownParser
│   ├── cli.py                  # 修改：SharedContext 注入、/save 命令、_save_last_qa()
│   ├── tools/
│   │   ├── knowledge_save.py   # 修改：新增 mode 参数、shared_context
│   │   └── knowledge_ingest.py # 修改：pattern 描述
│   ├── prompt/
│   │   └── builder.py          # 修改：SYSTEM_PROMPT 补充保存意图识别
│   └── manager/
│       └── store_manager.py    # 修改：ingest_directory pattern
└── saved_qa/                   # 新建目录：保存问答文件
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| REPL 与工具通信 | SharedContext 数据类 | 简单直接，避免复杂的依赖注入框架 |
| Markdown 解析方式 | 直接读取全文 | Markdown 无需复杂解析，保持简单 |
| 文件命名 | `qa_{YYYYMMDD_HHMMSS}.md` | 时间戳避免冲突，格式清晰可读 |
| 保存目录 | `saved_qa/`（项目根目录） | 集中管理，便于用户查看和编辑 |
| 入库方式 | 复用 `ingest_if_changed()` | 天然增量，避免重复入库 |
| mode 参数设计 | 复用 knowledge_save | 避免创建新工具，保持工具集精简 |
