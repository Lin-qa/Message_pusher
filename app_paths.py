import sys
from pathlib import Path


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve()
        for parent in executable.parents:
            if parent.suffix == ".app":
                return parent.parent
        return executable.parent
    return Path(__file__).resolve().parent


def get_config_file() -> Path:
    return get_app_dir() / "message_pusher_config.json"


def get_cache_file() -> Path:
    return get_app_dir() / "message_pusher_cache.json"
