"""Manifest 管理器，负责增量入库判断"""

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ManifestEntry:
    """Manifest 条目"""

    md5: str
    chunks: int
    ingested_at: str


class ManifestManager:
    """Manifest 管理器，负责增量入库判断"""

    def __init__(self, manifest_path: str = ".rag/manifest.json"):
        """
        初始化 Manifest 管理器

        Args:
            manifest_path: manifest 文件路径
        """
        self.manifest_path = manifest_path
        self._data: dict[str, ManifestEntry] = {}
        self._load()

    def _load(self) -> None:
        """加载 manifest 文件"""
        if os.path.exists(self.manifest_path):
            try:
                with open(self.manifest_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                    self._data = {
                        k: ManifestEntry(**v) for k, v in raw.items()
                    }
            except (json.JSONDecodeError, KeyError):
                self._data = {}
        else:
            self._data = {}

    def _save(self) -> None:
        """保存 manifest 文件"""
        os.makedirs(os.path.dirname(self.manifest_path) or ".", exist_ok=True)

        # 使用临时文件写入，完成后替换，防止写入中断导致数据损坏
        tmp_path = self.manifest_path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(
                    {k: asdict(v) for k, v in self._data.items()},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            # 替换原文件
            if os.path.exists(self.manifest_path):
                os.replace(tmp_path, self.manifest_path)
            else:
                os.rename(tmp_path, self.manifest_path)
        except Exception:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise

    def compute_md5(self, filepath: str) -> str:
        """
        计算文件内容 MD5

        Args:
            filepath: 文件路径

        Returns:
            MD5 十六进制字符串
        """
        md5_hash = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                md5_hash.update(chunk)
        return md5_hash.hexdigest()

    def get(self, filepath: str) -> Optional[ManifestEntry]:
        """
        获取文件的 manifest 条目

        Args:
            filepath: 文件路径

        Returns:
            ManifestEntry 或 None
        """
        return self._data.get(filepath)

    def update(self, filepath: str, entry: ManifestEntry) -> None:
        """
        更新或新增文件条目

        Args:
            filepath: 文件路径
            entry: ManifestEntry 条目
        """
        self._data[filepath] = entry
        self._save()

    def remove(self, filepath: str) -> bool:
        """
        删除文件条目

        Args:
            filepath: 文件路径

        Returns:
            是否成功删除
        """
        if filepath in self._data:
            del self._data[filepath]
            self._save()
            return True
        return False

    def list_all(self) -> dict[str, ManifestEntry]:
        """
        返回所有条目

        Returns:
            filepath → ManifestEntry 映射
        """
        return dict(self._data)

    def create_entry(self, filepath: str, chunks: int) -> ManifestEntry:
        """
        创建新的 ManifestEntry

        Args:
            filepath: 文件路径（用于计算 MD5）
            chunks: 块数量

        Returns:
            新的 ManifestEntry
        """
        md5 = self.compute_md5(filepath)
        return ManifestEntry(
            md5=md5,
            chunks=chunks,
            ingested_at=datetime.now().isoformat(),
        )
