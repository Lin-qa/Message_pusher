import shutil
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ENTRY_FILE = BASE_DIR / "message_pusher_gui.py"
CONFIG_FILE = BASE_DIR / "message_pusher_config.json"
CACHE_FILE = BASE_DIR / "message_pusher_cache.json"
APP_NAME = "message_pusher"


def copy_default_file(source_file: Path, target_file: Path) -> None:
    if target_file.exists():
        print(f"保留已有文件：{target_file}")
        return

    shutil.copy2(source_file, target_file)
    print(f"创建默认文件：{target_file}")


def main() -> None:
    if sys.platform != "darwin":
        print("当前不是 macOS，生成 .app 请在 macOS 上运行 build_app.py。")
        return

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        APP_NAME,
        "--hidden-import",
        "kafka",
        "--hidden-import",
        "paho.mqtt.client",
        str(ENTRY_FILE),
    ]

    subprocess.run(command, cwd=BASE_DIR, check=True)

    output_dir = BASE_DIR / "dist"
    output_dir.mkdir(parents=True, exist_ok=True)
    copy_default_file(CONFIG_FILE, output_dir / CONFIG_FILE.name)

    if CACHE_FILE.exists():
        copy_default_file(CACHE_FILE, output_dir / CACHE_FILE.name)

    print(f"打包完成：{output_dir / f'{APP_NAME}.app'}")
    print(f"配置文件：{output_dir / CONFIG_FILE.name}")


if __name__ == "__main__":
    main()
