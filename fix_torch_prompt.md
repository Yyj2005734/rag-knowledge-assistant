# 修复 RAG 项目 torch 依赖问题

## 问题

运行 `python -m rag` 报错：
```
OSError: [WinError 1114] 动态链接库(DLL)初始化例程失败。
Error loading "D:\program\knowledge_rag\venv\Lib\site-packages\torch\lib\c10.dll"
```

## 原因

`torch` 版本不兼容。`requirements.txt` 要求 `torch>=2.0.0,<2.3.0`，但实际安装了 `torch 2.12.1+cpu`（远超上限，且是特殊构建版本，DLL 加载失败）。

## 修复步骤

在 `D:\program\knowledge_rag` 项目的虚拟环境中执行：

```bash
# 1. 先卸载当前损坏的 torch
pip uninstall torch -y

# 2. 安装兼容版本（从 PyTorch 官方 CPU 源）
pip install "torch>=2.0.0,<2.3.0" --index-url https://download.pytorch.org/whl/cpu

# 3. 验证安装
python -c "import torch; print(torch.__version__)"

# 4. 验证项目能正常启动
python -m rag
```

## 注意

- 不要卸载 `transformers` 和 `sentence-transformers`，项目需要它们
- 使用 `--index-url https://download.pytorch.org/whl/cpu` 确保下载干净的 CPU 版本
- 如果 PyTorch 官方源下载慢，可以尝试镜像源：
  ```bash
  pip install "torch>=2.0.0,<2.3.0" -i https://pypi.tuna.tsinghua.edu.cn/simple
  ```
