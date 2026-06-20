# 第五章 Tasks：CLI 入口与增量入库

## 文件清单

| 操作 | 文件 | 职责 |
|------|------|------|
| 新建 | `src/manifest.py` | ManifestManager 类，manifest.json 读写、MD5 计算、文件锁 |
| 新建 | `src/__main__.py` | CLI 入口，argparse 子命令解析 |
| 新建 | `src/cli.py` | REPL 类，交互式问答循环 |
| 修改 | `src/manager/store_manager.py` | 新增 `ingest_if_changed()` 方法，修改 `ingest_directory()` |
| 修改 | `src/pipeline/rag.py` | 新增 `run_structured()` 方法返回结构化结果 |

---

## T1: 实现 ManifestManager

**文件：** `src/manifest.py`
**依赖：** 无
**步骤：**

1. 创建 `src/manifest.py` 文件
2. 导入所需模块：`json`, `hashlib`, `os`, `dataclasses`, `datetime`
3. 定义 `ManifestEntry` dataclass：
   - `md5: str` — 文件内容 MD5
   - `chunks: int` — 块数量
   - `ingested_at: str` — 入库时间 ISO 格式
4. 定义 `ManifestManager` 类：
   - `__init__(self, manifest_path: str = ".rag/manifest.json")`
   - `compute_md5(self, filepath: str) -> str` — 计算文件内容 MD5
   - `get(self, filepath: str) -> ManifestEntry | None` — 获取条目
   - `update(self, filepath: str, entry: ManifestEntry) -> None` — 更新条目
   - `remove(self, filepath: str) -> bool` — 删除条目
   - `list_all(self) -> dict[str, ManifestEntry]` — 列出所有条目
5. 实现 `_load()` 和 `_save()` 私有方法处理 JSON 读写
6. 实现文件锁逻辑（`_lock` / `_unlock` 方法）

**验证：** 运行以下测试
```bash
python -c "
from src.manifest import ManifestManager, ManifestEntry
import os

# 测试基本操作
mm = ManifestManager('.rag/test_manifest.json')
entry = ManifestEntry(md5='abc123', chunks=10, ingested_at='2026-06-15T10:00:00')
mm.update('/test/file.docx', entry)
assert mm.get('/test/file.docx') == entry
assert mm.remove('/test/file.docx')
assert mm.get('/test/file.docx') is None
os.remove('.rag/test_manifest.json')
print('ManifestManager 测试通过')
"
```

---

## T2: StoreManager 新增增量方法

**文件：** `src/manager/store_manager.py`
**依赖：** T1
**步骤：**

1. 在文件顶部导入 `ManifestManager` 和 `ManifestEntry`
2. 修改 `ingest()` 方法，增加可选参数 `manifest: ManifestManager = None`
3. 新增 `ingest_if_changed(self, filepath: str, manifest: ManifestManager) -> dict` 方法：
   - 调用 `manifest.compute_md5(filepath)` 计算 MD5
   - 调用 `manifest.get(filepath)` 获取已有条目
   - 如果 MD5 相同，返回 `{"status": "skipped", "filepath": filepath}`
   - 如果 MD5 不同或条目不存在：
     - 如果已有条目，调用 `self.delete_file(filepath)` 删除旧数据
     - 调用 `self.ingest(filepath)` 入库
     - 调用 `manifest.update(filepath, entry)` 更新 manifest
     - 返回入库结果
4. 修改 `ingest_directory()` 方法：
   - 增加可选参数 `manifest: ManifestManager = None`
   - 如果提供 manifest，循环中调用 `ingest_if_changed()` 而非 `ingest()`
   - 统计 success/failed/skipped 数量
   - 返回 `IngestStats` 结构（使用 dict 模拟）
5. 新增 `stats_with_manifest(self, manifest: ManifestManager) -> dict` 方法，合并向量库统计和 manifest 统计

**验证：** 运行以下测试
```bash
python -c "
from src.manager.store_manager import StoreManager
from src.manifest import ManifestManager

# 测试增量入库
sm = StoreManager()
mm = ManifestManager('.rag/test_manifest.json')

# 第一次入库
result1 = sm.ingest_if_changed('docx/test_redis.docx', mm)
assert result1['status'] == 'success'

# 第二次入库（应跳过）
result2 = sm.ingest_if_changed('docx/test_redis.docx', mm)
assert result2['status'] == 'skipped'

os.remove('.rag/test_manifest.json')
print('增量入库测试通过')
"
```

---

## T3: RAGPipeline 新增结构化返回

**文件：** `src/pipeline/rag.py`
**依赖：** 无
**步骤：**

1. 在文件顶部导入 `dataclasses` 模块
2. 定义 `SourceRef` dataclass：
   - `filename: str`
   - `filepath: str`
   - `chunk_index: int`
   - `content: str`
3. 定义 `RAGResult` dataclass：
   - `answer: str`
   - `sources: list[SourceRef]`
   - `question: str`
4. 新增 `run_structured()` 方法：
   - 参数：`question: str, top_k: int = 5, history: list[ChatMessage] = None`
   - 调用 `self.store_manager.query(question, top_k=top_k)` 获取上下文
   - 调用 `PromptBuilder.build(question, contexts)` 构建 prompt
   - 如果有 history，将 history 插入到 system prompt 之后、user message 之前
   - 调用 `self.generator.generate(messages, stream=False)` 获取完整回答
   - 从 contexts 中提取 `SourceRef` 列表
   - 返回 `RAGResult(answer=answer, sources=sources, question=question)`

**验证：** 运行以下测试
```bash
python -c "
from src.pipeline.rag import RAGPipeline, RAGResult
from src.manager.store_manager import StoreManager
from src.generator.llm import LLMGenerator
from src.config.loader import ConfigLoader

config = ConfigLoader()
sm = StoreManager()
llm = LLMGenerator(config.get_llm_config())
pipeline = RAGPipeline(sm, llm)

result = pipeline.run_structured('什么是 Redis？')
assert isinstance(result, RAGResult)
assert len(result.answer) > 0
print(f'回答：{result.answer[:100]}...')
print(f'来源：{len(result.sources)} 个')
print('RAGResult 测试通过')
"
```

---

## T4: 实现 CLI 入口

**文件：** `src/__main__.py`
**依赖：** T1, T2, T3
**步骤：**

1. 创建 `src/__main__.py` 文件
2. 导入 `argparse`, `sys`, `os` 以及项目模块
3. 定义 `main()` 函数：
   - 创建 `ArgumentParser`，设置 description
   - 添加子命令：`ingest`, `ask`, `list`, `stats`, `delete`
   - `ingest` 子命令：`dirpath` 位置参数，`--pattern` 可选参数
   - `ask` 子命令：`question` 位置参数
   - `list` 子命令：无参数
   - `stats` 子命令：无参数
   - `delete` 子命令：`filename` 位置参数
   - 解析参数，根据子命令调用对应函数
   - 无子命令时调用 `run_repl()`
4. 定义 `cmd_ingest(args)` 函数：
   - 创建 StoreManager 和 ManifestManager
   - 调用 `ingest_directory()`
   - 打印统计报告
5. 定义 `cmd_ask(args)` 函数：
   - 创建 StoreManager、LLMGenerator、RAGPipeline
   - 调用 `run_structured()`
   - 打印回答和来源
6. 定义 `cmd_list(args)` 函数：
   - 创建 StoreManager
   - 调用 `list_files()`
   - 打印文件列表
7. 定义 `cmd_stats(args)` 函数：
   - 创建 StoreManager 和 ManifestManager
   - 调用 `stats_with_manifest()`
   - 打印统计信息
8. 定义 `cmd_delete(args)` 函数：
   - 创建 StoreManager 和 ManifestManager
   - 调用 `delete_file()` 删除向量数据
   - 调用 `manifest.remove()` 删除 manifest 条目
   - 打印删除结果
9. 使用 `if __name__ == "__main__": main()` 作为入口

**验证：** 运行以下命令
```bash
# 测试 list 子命令
python -m rag list

# 测试 stats 子命令
python -m rag stats

# 测试帮助
python -m rag --help
```

---

## T5: 实现 REPL 交互器

**文件：** `src/cli.py`
**依赖：** T3, T4
**步骤：**

1. 创建 `src/cli.py` 文件
2. 导入 `sys`, `os` 以及项目模块
3. 定义 `REPL` 类：
   - `__init__(self, store_manager, generator, max_history: int = 10)`
   - 属性：`pipeline`, `history: list[ChatMessage]`, `max_history`
4. 实现 `run(self)` 方法：
   - 打印欢迎信息
   - 进入 while True 循环
   - 使用 `input("rag> ")` 读取用户输入
   - 处理 Ctrl+C：捕获 `KeyboardInterrupt`，打印退出信息，break
   - 处理 `/quit`：break
   - 处理其他斜杠命令：调用 `_handle_command()`
   - 处理普通问题：调用 `_ask()`
5. 实现 `_handle_command(self, command: str) -> None` 方法：
   - `/clear`：清空 `self.history`，打印确认
   - `/sources`：调用 `store_manager.list_files()`，打印文件列表
   - `/stats`：调用 `store_manager.stats()`，打印统计
   - `/help`：打印帮助信息
   - 未知命令：打印错误提示
6. 实现 `_ask(self, question: str) -> None` 方法：
   - 调用 `self.pipeline.run_structured(question, history=self.history)`
   - 使用 `rich.console.Console` 和 `rich.markdown.Markdown` 渲染回答
   - 调用 `_format_sources()` 打印来源
   - 将 question 和 answer 添加到 `self.history`
   - 如果 `len(self.history) > self.max_history`，移除最早的记录
7. 实现 `_format_sources(self, sources: list) -> str` 方法：
   - 格式化为 `[来源: filename · 块 N]` 格式

**验证：** 运行以下命令
```bash
# 进入 REPL，测试基本问答和命令
python -m rag

# 在 REPL 中测试：
# 1. 输入问题 "什么是 Redis？"
# 2. 输入 /stats
# 3. 输入 /sources
# 4. 输入 /clear
# 5. 输入 /help
# 6. 输入 /quit
```

---

## T6: 修改 __main__.py 接入 REPL

**文件：** `src/__main__.py`
**依赖：** T5
**步骤：**

1. 在 `__main__.py` 顶部导入 `REPL`
2. 修改无子命令时的逻辑：
   - 创建 StoreManager、LLMGenerator、RAGPipeline
   - 创建 REPL 实例
   - 调用 `repl.run()`
3. 添加 `--history` 参数到根 parser，控制历史轮数（默认 10）

**验证：** 运行以下命令
```bash
# 测试无子命令进入 REPL
python -m rag

# 测试带参数进入 REPL
python -m rag --history 5
```

---

## 执行顺序

```
T1 (ManifestManager)
    │
    ├──→ T2 (StoreManager 增量方法)
    │
    └──→ T3 (RAGPipeline 结构化返回)
            │
            └──→ T5 (REPL 交互器)
                    │
                    └──→ T6 (修改 __main__.py 接入 REPL)
                            
T4 (CLI 入口) ──→ T6
```

**并行执行：** T2 和 T3 可以并行开发，无相互依赖
