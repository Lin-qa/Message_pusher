import shutil
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ENTRY_FILE = BASE_DIR / "message_pusher_gui.py"
CONFIG_FILE = BASE_DIR / "message_pusher_config.json"
CACHE_FILE = BASE_DIR / "message_pusher_cache.json"
APP_NAME = "message_pusher"


def main() -> None:
    if sys.platform != "darwin":
        print("当前不是 macOS，生成 .app 请在 macOS 上运行 build_app.py。")
        return

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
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
    shutil.copy2(CONFIG_FILE, output_dir / CONFIG_FILE.name)

    if CACHE_FILE.exists():
        shutil.copy2(CACHE_FILE, output_dir / CACHE_FILE.name)

    print(f"打包完成：{output_dir / f'{APP_NAME}.app'}")
    print(f"配置文件：{output_dir / CONFIG_FILE.name}")


if __name__ == "__main__":
    main()
