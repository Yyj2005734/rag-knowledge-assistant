# 第五章 Spec：CLI 入口与增量入库

## 背景

当前 RAG 系统已有完整的入库和查询能力（StoreManager、FaissVectorStore、HybridRetriever），但缺乏用户友好的交互方式。每次使用都需要编写 Python 脚本调用 API，无法批量处理文件，重复入库会产生重复数据，查询结果不显示来源出处。

本章目标是让 RAG 系统从"能用"变成"好用"：提供命令行工具，支持批量导入整个目录，增量入库避免重复，查询结果标注来源，交互式 REPL 支持连续对话。

## 目标

- 提供 `python -m rag` 命令行入口，支持子命令操作
- 支持批量入库：递归扫描目录下所有 .docx/.pdf 文件
- 增量入库：通过 MD5 比对避免重复入库
- 查询结果展示来源引用（文件名 + 块序号）
- 交互式 REPL：连续对话，支持历史管理和内置命令

## 功能需求

### F1: CLI 入口

提供 `python -m rag` 命令行入口，使用 argparse 实现以下子命令：

- `ingest <目录>`：批量入库指定目录
- `ask <问题>`：单次问答
- `list`：列出已入库文件
- `stats`：查看统计信息
- `delete <文件名>`：删除指定文件

不带子命令时进入交互式问答模式。

### F2: 批量入库

`ingest <目录>` 命令：
- 递归扫描目录下所有 .docx 和 .pdf 文件
- 逐个调用 StoreManager 的入库方法
- 汇总统计成功/失败/跳过数量并打印报告
- 支持指定文件名过滤（如 `ingest <目录> test_redis.docx`）

### F3: 增量入库

在项目根目录维护 `.rag/manifest.json` 文件，记录每个已入库文件的元数据：

```json
{
  "filepath": {
    "md5": "文件内容 MD5",
    "chunks": "块数量",
    "ingested_at": "入库时间"
  }
}
```

入库逻辑：
- 入库前计算文件内容 MD5
- MD5 相同则跳过，计入"跳过"统计
- MD5 不同则先删除旧数据，再重新入库
- manifest 读写加文件锁防并发冲突

### F4: 来源引用展示

改造 PromptBuilder 和 RAGPipeline：
- 参考资料拼接时带上文件名和块序号
- RAGPipeline.run() 返回结构化结果（answer 文本 + sources 来源列表）
- 终端输出时在回答下方打印引用来源，格式：`[来源: filename · 块 N]`

### F5: 交互式 REPL

`python -m rag` 不带子命令时进入交互式问答模式：
- 循环读取用户输入（input()）
- 维护最近 N 轮对话历史注入上下文
- 支持内置斜杠命令：
  - `/clear`：清空对话历史
  - `/sources`：列出已入库文件
  - `/stats`：查看统计信息
  - `/help`：显示帮助
  - `/quit`：退出
- 回答使用 rich 做 Markdown 渲染和颜色高亮
- Ctrl+C 优雅退出，不报错

### F6: StoreManager 增量方法

StoreManager 新增方法：
- `ingest_if_changed(filepath)`：封装增量逻辑（MD5 比对 → 跳过/删除重入）
- `ingest_directory()` 改为调用 `ingest_if_changed()` 而非直接 `ingest()`

## 非功能需求

### N1: 健壮性

- 文件操作使用 with 语句
- 外部资源必须有超时设置
- 异常处理具体化，禁止裸 except
- Ctrl+C 优雅退出

### N2: 可维护性

- manifest 独立于向量存储，两层解耦
- FaissVectorStore 不需要改动，增量判断在 StoreManager 层完成
- 使用 dataclass 定义数据结构
- 类型标注完整

### N3: 用户体验

- 命令输出清晰，包含统计信息
- 错误信息友好
- 交互模式使用 rich 渲染

## 不做的事

- 多轮对话上下文压缩（留给后续阶段）
- 流式逐字输出（留给后续阶段）
- 简易 UI（TUI/Web）（留给后续阶段）
- 文件格式解析器的修改（使用现有 parser）
- 向量存储底层改动（FaissVectorStore 保持不变）

## 验收标准

| ID | 验收标准 |
|----|----------|
| AC1 | `python -m rag ingest ./docx/` 可递归导入目录下所有 .docx/.pdf 文件，打印成功/失败/跳过数量 |
| AC2 | 重复执行 `python -m rag ingest ./docx/`，第二次应全部跳过，stats 数量不变 |
| AC3 | 修改一个文件内容后重新 ingest，该文件 chunks 更新，其他文件不变 |
| AC4 | `python -m rag delete test_redis.docx` 后 stats 减少对应 chunks |
| AC5 | `python -m rag ask "问题"` 输出回答并附带来源引用：`[来源: filename · 块 N]` |
| AC6 | `python -m rag` 进入交互模式，连续提 2 个问题（第二轮带上上下文） |
| AC7 | 交互模式支持 /clear、/sources、/stats、/help、/quit 命令 |
| AC8 | Ctrl+C 退出不报错 |
| AC9 | manifest.json 正确记录已入库文件的 MD5、chunks、时间戳 |
