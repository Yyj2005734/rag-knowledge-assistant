"""REPL 交互器，提供交互式问答"""

import sys
import time
from typing import Union

from rich.console import Console

from src.config.loader import ChatConfig
from src.context import SharedContext
from src.generator.llm import ChatMessage, LLMGenerator
from src.manager.store_manager import StoreManager
from src.pipeline.rag import RAGPipeline, SourceRef
from src.pipeline.react import ReActEngine, ReActEvent, ReActEventType
from src.prompt.builder import PromptBuilder


class REPL:
    """交互式问答 REPL"""

    def __init__(
        self,
        pipeline: RAGPipeline | ReActEngine,
        store_manager: StoreManager,
        tool_registry: "ToolRegistry",
        chat_config: ChatConfig = None,
        shared_context: SharedContext = None,
    ):
        """
        初始化 REPL

        Args:
            pipeline: RAG Pipeline 实例
            store_manager: StoreManager 实例
            tool_registry: 工具注册中心
            chat_config: 会话配置
            shared_context: 共享上下文
        """
        self.pipeline = pipeline
        self.store_manager = store_manager
        self.tool_registry = tool_registry
        self.max_history = (chat_config or ChatConfig()).max_history
        self._turn_count = 0
        self.history: list[ChatMessage] = []
        self.console = Console()

        # 来源显示状态
        self._last_sources: list[SourceRef] = []

        # 共享上下文和问答缓存
        self.shared_context = shared_context or SharedContext()
        self._last_qa: tuple[str, str] | None = None

    def run(self) -> None:
        """运行 REPL 主循环"""
        # 简洁头部
        llm_config = self.pipeline.generator.config
        self.console.print(
            f"[bold blue]Knowledge-RAG[/bold blue]  "
            f"[dim]{llm_config.model}  [Streaming][/dim]"
        )
        self.console.print(
            "[dim]输入问题开始对话，/help 查看命令，Ctrl+C 退出[/dim]\n"
        )

        while True:
            try:
                user_input = input("\033[1;36mrag>\033[0m ").strip()
            except (KeyboardInterrupt, EOFError):
                self.console.print("\n[yellow]再见！[/yellow]")
                break

            if not user_input:
                continue

            if user_input.startswith("/"):
                self._handle_command(user_input)
                continue

            self._ask(user_input)

    def _handle_command(self, command: str) -> None:
        """处理内置命令"""
        cmd = command.lower().strip()

        if cmd == "/clear":
            self.history.clear()
            self._turn_count = 0
            self.console.print("[green]对话历史已清空[/green]")

        elif cmd == "/sources":
            files = self.store_manager.list_files()
            if not files:
                self.console.print("[yellow]暂无已入库文件[/yellow]")
            else:
                self.console.print("[bold]已入库文件：[/bold]")
                for f in files:
                    self.console.print(f"  - {f}")

        elif cmd == "/refs":
            self._show_refs()

        elif cmd == "/stats":
            stats = self.store_manager.stats()
            self.console.print("[bold]统计信息：[/bold]")
            self.console.print(f"  总块数：{stats['total_chunks']}")
            self.console.print(f"  总文件数：{stats['total_files']}")
            self.console.print(f"  Embedding 提供者：{stats['embedding_provider']}")
            self.console.print(f"  Embedding 维度：{stats['embedding_dimension']}")

        elif cmd == "/save":
            self._save_last_qa()

        elif cmd == "/help":
            self.console.print(
                "[bold]可用命令：[/bold]\n"
                "  /clear   - 清空对话历史\n"
                "  /sources - 列出已入库文件\n"
                "  /refs    - 显示上一次回答的引用来源\n"
                "  /stats   - 查看统计信息\n"
                "  /save    - 保存上一轮问答到知识库\n"
                "  /help    - 显示帮助\n"
                "  /quit    - 退出"
            )

        elif cmd == "/quit":
            self.console.print("[yellow]再见！[/yellow]")
            raise SystemExit(0)

        else:
            self.console.print(f"[red]未知命令：{command}[/red]")

    def _save_last_qa(self) -> None:
        """保存最近一轮问答到知识库"""
        import time
        from datetime import datetime
        from pathlib import Path

        from src.manifest import ManifestManager

        if not self._last_qa:
            self.console.print("[yellow]没有可保存的对话，请先进行一轮问答[/yellow]")
            return

        question, answer = self._last_qa

        # 生成 Markdown 内容
        content = f"# {question}\n\n{answer}"

        # 确定保存目录
        save_dir = Path(__file__).parent.parent / "saved_qa"
        save_dir.mkdir(exist_ok=True)

        # 生成文件名
        filename = f"qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        filepath = save_dir / filename

        # 写入文件
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        # 构建 manifest 并入库
        start_time = time.time()
        manifest = ManifestManager()
        result = self.store_manager.ingest_if_changed(str(filepath), manifest)
        elapsed = time.time() - start_time

        # 打印结果
        self.console.print(f"[green]已保存问答到知识库[/green]")
        self.console.print(f"  文件名: {filename}")
        self.console.print(f"  分块数: {result.get('chunks', 0)}")
        self.console.print(f"  耗时: {elapsed:.1f}s")

    def _show_refs(self) -> None:
        """显示上一次回答的引用来源"""
        if not self._last_sources:
            self.console.print("[yellow]暂无引用来源[/yellow]")
            return

        self.console.print(f"[bold]检索到 {len(self._last_sources)} 个文档块：[/bold]")

        seen = set()
        for i, src in enumerate(self._last_sources, 1):
            key = f"{src.filename}:{src.chunk_index}"
            if key not in seen:
                seen.add(key)
                self.console.print(
                    f"  [dim]{i}. {src.filename} · 块 {src.chunk_index}[/dim]"
                )
                # 显示内容摘要（前 100 字符）
                content_preview = src.content[:100].replace("\n", " ")
                if len(src.content) > 100:
                    content_preview += "..."
                self.console.print(f"     [dim]{content_preview}[/dim]")

    def _ask(self, question: str) -> None:
        """处理用户问题"""
        self._turn_count += 1
        start_time = time.time()

        try:
            # 创建流式生成器
            gen = self.pipeline.run(
                question,
                history=self.history,
            )

            # 用 spinner 覆盖「检索 + LLM 首 token」全过程
            with self.console.status("[dim]思考中...[/dim]", spinner="dots") as status:
                # 等待第一个 ANSWER 事件
                first_answer = None
                for event in gen:
                    if isinstance(event, ReActEvent):
                        if event.type == ReActEventType.TOOL_CALL:
                            status.stop()
                            params_str = ", ".join(
                                f"{k}={v}" for k, v in (event.tool_params or {}).items()
                            )
                            self.console.print(f"\n[dim]⚙ {event.tool_name}({params_str})[/dim]")
                        elif event.type == ReActEventType.TOOL_RESULT:
                            icon = "✓" if event.tool_success else "✗"
                            self.console.print(
                                f"[dim]{icon} {event.tool_name} {event.tool_elapsed}s[/dim]"
                            )
                        elif event.type == ReActEventType.ANSWER:
                            first_answer = event.content
                            break
                        elif event.type == ReActEventType.THOUGHT:
                            pass  # 默认不显示思考过程
                        elif event.type == ReActEventType.DONE:
                            break
                    else:
                        # 兼容旧格式（纯字符串）
                        first_answer = str(event)
                        break

                status.stop()

            # 流式打印
            answer_parts: list[str] = []
            if first_answer is not None:
                self.console.print(first_answer, end="")
                sys.stdout.flush()
                answer_parts.append(first_answer)

            # 打印剩余事件
            for event in gen:
                if isinstance(event, ReActEvent):
                    if event.type == ReActEventType.TOOL_CALL:
                        params_str = ", ".join(
                            f"{k}={v}" for k, v in (event.tool_params or {}).items()
                        )
                        self.console.print(f"\n[dim]⚙ {event.tool_name}({params_str})[/dim]")
                    elif event.type == ReActEventType.TOOL_RESULT:
                        icon = "✓" if event.tool_success else "✗"
                        self.console.print(
                            f"[dim]{icon} {event.tool_name} {event.tool_elapsed}s[/dim]"
                        )
                    elif event.type == ReActEventType.ANSWER:
                        self.console.print(event.content, end="")
                        sys.stdout.flush()
                        answer_parts.append(event.content)
                    elif event.type == ReActEventType.DONE:
                        break
                else:
                    # 兼容旧格式
                    self.console.print(event, end="")
                    sys.stdout.flush()
                    answer_parts.append(str(event))

            answer = "".join(answer_parts)

            # 缓存最近一轮问答
            self._last_qa = (question, answer)
            self.shared_context.last_question = question
            self.shared_context.last_answer = answer

            # 从 pipeline.last_contexts 获取引用来源
            self._last_sources = [
                SourceRef(
                    filename=ctx.metadata.filename,
                    filepath=ctx.metadata.filepath,
                    chunk_index=ctx.chunk_index,
                    content=ctx.content,
                )
                for ctx in self.pipeline.last_contexts
            ]

            # 显示耗时
            elapsed = time.time() - start_time
            self.console.print(f"\n[dim]  耗时 {elapsed:.1f}s  轮数 {self._turn_count}[/dim]")

            # 保存历史
            self.history.append(ChatMessage(role="user", content=question))
            self.history.append(ChatMessage(role="assistant", content=answer))
            if len(self.history) > self.max_history * 2:
                self.history = self.history[-(self.max_history * 2):]

        except Exception as e:
            self.console.print(f"\n[red]错误：{e}[/red]")
