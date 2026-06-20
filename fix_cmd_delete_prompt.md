# 修复 __main__.py cmd_delete manifest 清理逻辑

## 背景

`routes.py` 的 `delete_file` 已简化为 basename 匹配，但 `__main__.py` 的 `cmd_delete()` 还是旧的三重删除逻辑，需要统一。

项目路径：`D:\program\knowledge_rag`

## 修改文件

**文件**：`src/__main__.py`，`cmd_delete()` 函数

**当前代码**（约第 250-270 行）：
```python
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

    # 删除 manifest 条目（尝试多种路径格式）
    removed = manifest.remove(matched_file)
    # 尝试相对路径
    rel_path = os.path.relpath(matched_file, ".")
    manifest.remove(rel_path)
    # 尝试 basename 匹配
    for key in list(manifest.list_all().keys()):
        if os.path.basename(key) == filename:
            manifest.remove(key)
            removed = True

    console.print(f"[green]已删除 manifest 条目[/green]")
```

**修改为**（与 routes.py 的 delete_file 保持一致）：
```python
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
```

**改动**：
1. 删除 `manifest.remove(matched_file)` 和 `manifest.remove(rel_path)` 两行
2. 删除 `removed = True` 赋值
3. 将 `os.path.basename(key) == filename` 改为 `os.path.basename(key) == target_name`（用 basename 匹配更准确）
4. 用 `target_name = os.path.basename(matched_file)` 提前计算

## 验证

```bash
cd D:\program\knowledge_rag
python -m rag delete "某个文件名.docx"
```

确认输出正常，manifest 条目被正确删除。
