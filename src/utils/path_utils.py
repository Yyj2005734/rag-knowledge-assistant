"""路径处理工具"""

import os


def normalize_path(filepath: str) -> str:
    """
    统一路径格式为绝对路径

    Args:
        filepath: 文件路径（相对或绝对）

    Returns:
        绝对路径
    """
    # 转换为绝对路径
    abs_path = os.path.abspath(filepath)
    # 统一使用正斜杠（Windows 兼容）
    return abs_path.replace("\\", "/")


def paths_match(path1: str, path2: str) -> bool:
    """
    比较两个路径是否指向同一文件

    Args:
        path1: 路径 1
        path2: 路径 2

    Returns:
        是否相同
    """
    return normalize_path(path1) == normalize_path(path2)
