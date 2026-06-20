# 第五章 Plan：CLI 入口与增量入库

## 架构概览

在现有 RAG 系统基础上新增 CLI 层和增量管理器，保持核心组件不变：

```
┌─────────────────────────────────────────────────────────────┐
│                      CLI 层 (__main__.py)                    │
│  argparse 子命令 → 交互式 REPL → rich 渲染                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              增量管理器 (ManifestManager)                     │
│  manifest.json 读写 → MD5 计算 → 文件锁                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   StoreManager (已有)                        │
│  ingest() / query() / delete_file() / stats()              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│          HybridRetriever / FaissVectorStore (已有)           │
└─────────────────────────────────────────────────────────────┘
```

## 核心数据结构

### RAGResult

RAG 问答的结构化返回结果。

```python
@dataclass
class RAGResult:
    """RAG 问答结果"""
    answer: str                              # 生成的回答
    sources: list[SourceRef]                 # 引用来源列表
    question: str                            # 原始问题
```

### SourceRef

来源引用信息。

```python
@dataclass
class SourceRef:
    """来源引用"""
    filename: str                            # 文件名
    filepath: str                            # 文件路径
    chunk_index: int                         # 块序号
    content: str                             # 原文内容（可选）
```

### ManifestEntry

manifest.json 中每个文件的记录。

```python
@dataclass
class ManifestEntry:
    """Manifest 条目"""
    md5: str                                 # 文件内容 MD5
    chunks: int                              # 块数量
    ingested_at: str                         # 入库时间 ISO 格式
```

### IngestStats

入库统计结果。

```python
@dataclass
class IngestStats:
    """入库统计"""
    total: int                               # 总文件数
    success: int                             # 成功数
    failed: int                              # 失败数
    skipped: int                             # 跳过数
    details: list[IngestDetail]              # 详细信息
```

### IngestDetail

单个文件的入库详情。

```python
@dataclass
class IngestDetail:
    """入库详情"""
    filepath: str                            # 文件路径
    status: str                              # "success" | "failed" | "skipped"
    chunks: int                              # 块数量（成功时）
    error: str                               # 错误信息（失败时）
    elapsed: float                           # 耗时（秒）
```

## 模块设计

### Module A: ManifestManager

**职责：** 管理 manifest.json，提供增量判断能力

**对外接口：**

```python
class ManifestManager:
    """Manifest 管理器，负责增量入库判断"""

    def __init__(self, manifest_path: str = ".rag/manifest.json"):
        """初始化，指定 manifest 文件路径"""

    def get(self, filepath: str) -> ManifestEntry | None:
        """获取文件的 manifest 条目，不存在返回 None"""

    def update(self, filepath: str, entry: ManifestEntry) -> None:
        """更新或新增文件条目"""

    def remove(self, filepath: str) -> bool:
        """删除文件条目，返回是否成功"""

    def list_all(self) -> dict[str, ManifestEntry]:
        """返回所有条目"""

    def compute_md5(self, filepath: str) -> str:
        """计算文件内容 MD5"""
```

**依赖：** 无外部依赖，仅使用标准库

### Module B: CLI 入口

**职责：** 提供命令行界面，解析参数，调度操作

**对外接口：**

```python
# __main__.py
def main() -> None:
    """主入口，解析 argparse 参数"""

def cmd_ingest(args) -> None:
    """处理 ingest 子命令"""

def cmd_ask(args) -> None:
    """处理 ask 子命令"""

def cmd_list(args) -> None:
    """处理 list 子命令"""

def cmd_stats(args) -> None:
    """处理 stats 子命令"""

def cmd_delete(args) -> None:
    """处理 delete 子命令"""

def run_repl(store_manager, generator) -> None:
    """运行交互式 REPL"""
```

**依赖：** StoreManager, ManifestManager, RAGPipeline, rich

### Module C: RAGPipeline 增强

**职责：** 返回结构化结果而非流式文本

**对外接口：**

```python
class RAGPipeline:
    # 新增方法
    def run_structured(
        self,
        question: str,
        top_k: int = 5,
        history: list[ChatMessage] = None
    ) -> RAGResult:
        """执行 RAG 问答，返回结构化结果"""
```

**依赖：** StoreManager, PromptBuilder, LLMGenerator

### Module D: StoreManager 增量方法

**职责：** 封装增量入库逻辑

**对外接口：**

```python
class StoreManager:
    # 新增方法
    def ingest_if_changed(
        self,
        filepath: str,
        manifest: ManifestManager
    ) -> IngestDetail:
        """增量入库：MD5 比对 → 跳过/删除重入"""

    # 修改方法
    def ingest_directory(
        self,
        dirpath: str,
        pattern: str = "*.docx|*.pdf"
    ) -> IngestStats:
        """批量入库，调用 ingest_if_changed"""
```

**依赖：** ManifestManager, HybridRetriever

### Module E: REPL 交互器

**职责：** 管理交互式问答循环

**对外接口：**

```python
class REPL:
    """交互式问答 REPL"""

    def __init__(
        self,
        pipeline: RAGPipeline,
        store_manager: StoreManager,
        max_history: int = 10
    ):
        """初始化"""

    def run(self) -> None:
        """运行 REPL 主循环"""

    def _handle_command(self, command: str) -> bool:
        """处理内置命令，返回是否已处理"""

    def _format_sources(self, sources: list[SourceRef]) -> str:
        """格式化来源引用"""
```

**依赖：** RAGPipeline, StoreManager, ManifestManager, rich

## 模块交互

### 交互流程

```
用户输入
    │
    ▼
┌─────────────────────────────────────────────────┐
│ __main__.py: 解析参数                            │
│   - 有子命令 → 调用对应 cmd_* 函数               │
│   - 无子命令 → 启动 REPL                         │
└─────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────┐
│ REPL / cmd_* 函数                               │
│   - 创建 ManifestManager                         │
│   - 创建 StoreManager                            │
│   - 创建 RAGPipeline                             │
│   - 调用 pipeline.run_structured()               │
└─────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────┐
│ RAGPipeline.run_structured()                    │
│   - 调用 store_manager.query() 获取上下文       │
│   - 调用 PromptBuilder.build() 构建 prompt      │
│   - 调用 generator.generate() 获取回答          │
│   - 组装 RAGResult 返回                         │
└─────────────────────────────────────────────────┘
```

### 入库流程

```
ingest 命令
    │
    ▼
┌─────────────────────────────────────────────────┐
│ StoreManager.ingest_directory()                 │
│   - 递归扫描目录，匹配 *.docx|*.pdf             │
│   - 对每个文件调用 ingest_if_changed()           │
│   - 汇总统计返回 IngestStats                     │
└─────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────┐
│ StoreManager.ingest_if_changed()                │
│   - 调用 manifest.compute_md5() 计算 MD5        │
│   - 调用 manifest.get() 获取已有条目            │
│   - MD5 相同 → 返回 skipped                     │
│   - MD5 不同 → 调用 delete_file() 删除旧数据    │
│   - 调用 ingest() 入库新数据                    │
│   - 调用 manifest.update() 更新 manifest        │
└─────────────────────────────────────────────────┘
```

## 文件组织

```
knowledge_rag/
├── src/
│   ├── __main__.py              — CLI 入口，argparse 子命令
│   ├── manifest.py              — ManifestManager 类
│   ├── cli.py                   — REPL 类，交互式问答
│   ├── manager/
│   │   └── store_manager.py     — 新增 ingest_if_changed() 方法
│   ├── pipeline/
│   │   └── rag.py               — 新增 run_structured() 方法
│   └── ...                      — 其他现有模块不变
├── .rag/
│   └── manifest.json            — 增量入库记录（运行时生成）
└── docx/
    └── ch05/
        └── ...
```

## 技术决策

| 决策点 | 选择 | 理由 |
|--------|------|------|
| manifest 存储位置 | `.rag/manifest.json` | 与向量存储 `.rag/` 目录统一，便于管理 |
| manifest 文件锁 | `fcntl.flock` (Linux/Mac) + `msvcrt.locking` (Windows) | 跨平台支持，并发安全 |
| REPL 历史存储 | 内存列表 | 简单实现，不需要持久化 |
| rich 渲染 | `rich.markdown.Markdown` + `rich.console.Console` | 支持 Markdown 渲染和颜色高亮 |
| 结构化返回 | 新增 `run_structured()` 而非修改原方法 | 保持向后兼容，流式和结构化并存 |
| 增量判断位置 | StoreManager 层 | 与向量存储解耦，manifest 独立管理 |
| 文件匹配模式 | `*.docx\|*.pdf` 支持多类型 | 统一扫描，无需多次调用 |
