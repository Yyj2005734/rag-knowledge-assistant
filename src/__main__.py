"""CLI 入口，提供命令行界面"""

import argparse
import os
import sys
from typing import Optional

from rich.console import Console
from rich.table import Table

from src.config.loader import ConfigLoader
from src.context import SharedContext
from src.generator.llm import LLMGenerator
from src.manifest import ManifestManager
from src.pipeline.rag import RAGPipeline
from src.manager.store_manager import StoreManager


console = Console()


def main() -> None:
    """主入口，解析 argparse 参数"""
    parser = argparse.ArgumentParser(
        prog="rag",
        description="RAG 知识库问答系统",
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # ingest 子命令
    ingest_parser = subparsers.add_parser("ingest", help="批量入库文件")
    ingest_parser.add_argument("dirpath", help="目录路径")
    ingest_parser.add_argument(
        "--pattern",
        default="*.docx|*.pdf",
        help="文件匹配模式（默认: *.docx|*.pdf）",
    )

    # ask 子命令
    ask_parser = subparsers.add_parser("ask", help="单次问答")
    ask_parser.add_argument("question", help="问题")

    # list 子命令
    subparsers.add_parser("list", help="列出已入库文件")

    # stats 子命令
    subparsers.add_parser("stats", help="查看统计信息")

    # delete 子命令
    delete_parser = subparsers.add_parser("delete", help="删除指定文件")
    delete_parser.add_argument("filename", help="文件名或路径")

    # 根参数
    parser.add_argument(
        "--history",
        type=int,
        default=10,
        help="REPL 历史轮数（默认: 10）",
    )

    args = parser.parse_args()

    if args.command is None:
        # 无子命令，进入 REPL
        from src.cli import REPL
        from src.tools.registry import ToolRegistry
        from src.tools.knowledge_query import KnowledgeQueryTool
        from src.tools.knowledge_save import KnowledgeSaveTool
        from src.tools.web_search import WebSearchTool
        from src.tools.system_info import SystemInfoTool
        from src.tools.knowledge_ingest import KnowledgeIngestTool
        from src.tools.knowledge_delete import KnowledgeDeleteTool
        from src.tools.knowledge_list import KnowledgeListTool
        from src.tools.knowledge_stats import KnowledgeStatsTool

        config_loader = ConfigLoader()
        store_manager = StoreManager()
        llm_generator = LLMGenerator(config_loader.get_llm_config())

        # 创建 Pipeline
        pipeline = RAGPipeline(
            store_manager=store_manager,
            generator=llm_generator,
        )

        # 创建共享上下文
        shared_context = SharedContext()

        # 创建工具注册中心
        tool_registry = ToolRegistry()
        tool_registry.register(KnowledgeQueryTool(store_manager))
        tool_registry.register(KnowledgeSaveTool(store_manager, shared_context=shared_context))
        tool_registry.register(WebSearchTool(config_loader))
        tool_registry.register(SystemInfoTool())
        tool_registry.register(KnowledgeIngestTool(store_manager))
        tool_registry.register(KnowledgeDeleteTool(store_manager))
        tool_registry.register(KnowledgeListTool())
        tool_registry.register(KnowledgeStatsTool(store_manager))

        # 创建 ReAct 引擎
        from src.pipeline.react import ReActEngine
        react_config = config_loader.get_react_config()
        react_engine = ReActEngine(
            pipeline=pipeline,
            tool_registry=tool_registry,
            max_tool_calls=react_config.max_tool_calls,
            fast_path_threshold=react_config.fast_path_threshold,
        )

        # 获取会话配置
        chat_config = config_loader.get_chat_config()

        repl = REPL(
            pipeline=react_engine,
            store_manager=store_manager,
            tool_registry=tool_registry,
            chat_config=chat_config,
            shared_context=shared_context,
        )
        repl.run()
    else:
        # 分发子命令
        command_map = {
            "ingest": cmd_ingest,
            "ask": cmd_ask,
            "list": cmd_list,
            "stats": cmd_stats,
            "delete": cmd_delete,
        }
        command_map[args.command](args)


def cmd_ingest(args: argparse.Namespace) -> None:
    """处理 ingest 子命令"""
    dirpath = args.dirpath
    pattern = args.pattern

    if not os.path.isdir(dirpath):
        console.print(f"[red]错误：目录不存在 - {dirpath}[/red]")
        sys.exit(1)

    store_manager = StoreManager()
    manifest = ManifestManager()

    console.print(f"[bold]开始入库：{dirpath}[/bold]")
    result = store_manager.ingest_directory(dirpath, pattern, manifest)

    # 打印报告
    table = Table(title="入库报告")
    table.add_column("指标", style="cyan")
    table.add_column("值", style="green")

    table.add_row("总文件数", str(result["total_files"]))
    table.add_row("成功", str(result["success"]))
    table.add_row("失败", str(result["failed"]))
    table.add_row("跳过", str(result["skipped"]))
    table.add_row("总块数", str(result["total_chunks"]))
    table.add_row("耗时", f"{result['total_elapsed']}s")

    console.print(table)

    # 打印失败详情
    failed = [d for d in result["details"] if "error" in d]
    if failed:
        console.print("\n[yellow]失败详情：[/yellow]")
        for item in failed:
            console.print(f"  - {item['filepath']}: {item['error']}")


def cmd_ask(args: argparse.Namespace) -> None:
    """处理 ask 子命令"""
    config_loader = ConfigLoader()
    store_manager = StoreManager()
    llm_generator = LLMGenerator(config_loader.get_llm_config())

    # 创建 Pipeline
    pipeline = RAGPipeline(
        store_manager=store_manager,
        generator=llm_generator,
    )

    # 创建共享上下文
    shared_context = SharedContext()

    # 创建工具注册中心
    from src.tools.registry import ToolRegistry
    from src.tools.knowledge_query import KnowledgeQueryTool
    from src.tools.knowledge_save import KnowledgeSaveTool
    from src.tools.web_search import WebSearchTool
    from src.tools.system_info import SystemInfoTool
    from src.tools.knowledge_ingest import KnowledgeIngestTool
    from src.tools.knowledge_delete import KnowledgeDeleteTool
    from src.tools.knowledge_list import KnowledgeListTool
    from src.tools.knowledge_stats import KnowledgeStatsTool

    tool_registry = ToolRegistry()
    tool_registry.register(KnowledgeQueryTool(store_manager))
    tool_registry.register(KnowledgeSaveTool(store_manager, shared_context=shared_context))
    tool_registry.register(WebSearchTool(config_loader))
    tool_registry.register(SystemInfoTool())
    tool_registry.register(KnowledgeIngestTool(store_manager))
    tool_registry.register(KnowledgeDeleteTool(store_manager))
    tool_registry.register(KnowledgeListTool())
    tool_registry.register(KnowledgeStatsTool(store_manager))

    # 创建 ReAct 引擎
    from src.pipeline.react import ReActEngine
    react_config = config_loader.get_react_config()
    react_engine = ReActEngine(
        pipeline=pipeline,
        tool_registry=tool_registry,
        max_tool_calls=react_config.max_tool_calls,
        fast_path_threshold=react_config.fast_path_threshold,
    )

    console.print(f"[bold]问题：{args.question}[/bold]\n")

    # 使用 ReAct 引擎流式生成回答
    from src.pipeline.react import ReActEvent, ReActEventType

    for event in react_engine.run(args.question):
        if isinstance(event, ReActEvent):
            if event.type == ReActEventType.TOOL_CALL:
                params_str = ", ".join(
                    f"{k}={v}" for k, v in (event.tool_params or {}).items()
                )
                console.print(f"\n[dim]⚙ {event.tool_name}({params_str})[/dim]")
            elif event.type == ReActEventType.TOOL_RESULT:
                icon = "✓" if event.tool_success else "✗"
                console.print(f"[dim]{icon} {event.tool_name} {event.tool_elapsed}s[/dim]")
            elif event.type == ReActEventType.ANSWER:
                console.print(event.content, end="")
            elif event.type == ReActEventType.DONE:
                break
        else:
            console.print(event, end="")
    console.print()


def cmd_list(args: argparse.Namespace) -> None:
    """处理 list 子命令"""
    store_manager = StoreManager()
    files = store_manager.list_files()

    if not files:
        console.print("[yellow]暂无已入库文件[/yellow]")
        return

    console.print("[bold]已入库文件：[/bold]")
    for f in files:
        console.print(f"  - {f}")


def cmd_stats(args: argparse.Namespace) -> None:
    """处理 stats 子命令"""
    store_manager = StoreManager()
    stats = store_manager.stats()

    table = Table(title="统计信息")
    table.add_column("指标", style="cyan")
    table.add_column("值", style="green")

    table.add_row("总块数", str(stats["total_chunks"]))
    table.add_row("总文件数", str(stats["total_files"]))
    table.add_row("Embedding 提供者", stats["embedding_provider"])
    table.add_row("Embedding 维度", str(stats["embedding_dimension"]))
    table.add_row("持久化目录", stats["persist_dir"])
    table.add_row("集合名称", stats["collection_name"])

    console.print(table)


def cmd_delete(args: argparse.Namespace) -> None:
    """处理 delete 子命令"""
    store_manager = StoreManager()
    manifest = ManifestManager()

    filename = args.filename

    # 尝试匹配文件路径
    files = store_manager.list_files()
    matched_file = None
    for f in files:
        if f == filename or os.path.basename(f) == filename:
            matched_file = f
            break

    if not matched_file:
        console.print(f"[red]错误：未找到文件 - {filename}[/red]")
        sys.exit(1)

    # 删除向量数据
    deleted = store_manager.delete_file(matched_file)
    console.print(f"[green]已删除向量数据：{deleted} 条记录[/green]")

    # 统一用 basename 匹配删除 manifest 条目
    target_name = os.path.basename(matched_file)
    for key in list(manifest.list_all().keys()):
        if os.path.basename(key) == target_name:
            manifest.remove(key)

    console.print(f"[green]已删除 manifest 条目[/green]")


if __name__ == "__main__":
    main()
