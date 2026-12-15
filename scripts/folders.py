"""Git 不保存空目录。"""
from pathlib import Path
from scripts.base import DIRECTORIES

if __name__ == "__main__":
    for name in DIRECTORIES:
        Path(name).mkdir(parents=True, exist_ok=True)
