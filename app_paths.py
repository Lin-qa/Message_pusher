import sys
from pathlib import Path


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve()
        for parent in executable.parents:
            if parent.suffix == ".app":
                # macOS: message_pusher.app/Contents/MacOS/message_pusher -> app 同级目录
                return parent.parent
        # Windows: message_pusher.exe -> exe 同级目录
        return executable.parent

    # PyCharm: 当前源码文件所在目录
    return Path(__file__).resolve().parent


def get_config_file() -> Path:
    return get_app_dir() / "message_pusher_config.json"


def get_cache_file() -> Path:
    return get_app_dir() / "message_pusher_cache.json"
