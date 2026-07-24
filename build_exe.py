import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ENTRY_FILE = BASE_DIR / "message_pusher_gui.py"
CONFIG_FILE = BASE_DIR / "message_pusher_config.json"
CACHE_FILE = BASE_DIR / "message_pusher_cache.json"
APP_NAME = "message_pusher"
SPEC_FILE = BASE_DIR / f"{APP_NAME}.spec"
REQUIRED_MODULES = (
    ("PyInstaller", "pyinstaller"),
    ("kafka", "kafka-python"),
    ("paho.mqtt.client", "paho-mqtt"),
)


def copy_default_file(source_file: Path, target_file: Path) -> None:
    if target_file.exists():
        print(f"保留已有文件：{target_file}")
        return

    shutil.copy2(source_file, target_file)
    print(f"创建默认文件：{target_file}")


def check_dependencies() -> None:
    missing_packages = []

    for module_name, package_name in REQUIRED_MODULES:
        try:
            module_missing = find_spec(module_name) is None
        except ModuleNotFoundError:
            module_missing = True

        if module_missing:
            missing_packages.append(package_name)

    if missing_packages:
        packages = " ".join(missing_packages)
        raise RuntimeError(
            "当前 Python 环境缺少打包依赖，请先执行：\n"
            f"{sys.executable} -m pip install {packages}"
        )


def remove_old_spec_file() -> None:
    if SPEC_FILE.exists():
        SPEC_FILE.unlink()
        print(f"删除旧打包配置：{SPEC_FILE}")


def main() -> None:
    if os.name != "nt":
        print("如果最终要 .exe，请把这个目录放到 Windows 上运行 build_exe.py。")
        return

    check_dependencies()
    remove_old_spec_file()

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--noconsole",
        "--name",
        APP_NAME,
        "--collect-all",
        "kafka",
        "--collect-submodules",
        "kafka",
        "--collect-data",
        "kafka",
        "--hidden-import",
        "kafka.protocol.schemas.resources",
        "--collect-all",
        "paho",
        str(ENTRY_FILE),
    ]

    subprocess.run(command, cwd=BASE_DIR, check=True)

    output_dir = BASE_DIR / "dist" / APP_NAME
    output_dir.mkdir(parents=True, exist_ok=True)
    copy_default_file(CONFIG_FILE, output_dir / CONFIG_FILE.name)

    if CACHE_FILE.exists():
        copy_default_file(CACHE_FILE, output_dir / CACHE_FILE.name)

    print(f"打包完成：{output_dir}")


if __name__ == "__main__":
    main()
