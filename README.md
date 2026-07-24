# Message Pusher

一个本地消息推送工具，支持通过图形界面向 MQTT 或 Kafka 发送 JSON 消息。

## 功能

- 发送页面：编辑 JSON 消息并发送到 MQTT 或 Kafka
- 发送缓存：记录上次发送时间、消息内容、Topic 和发送结果
- 配置页面：在界面里修改 `message_pusher_config.json`
- 支持 PyCharm 直接运行
- 支持 Windows 打包 exe
- 支持 macOS 打包 app

## 目录说明

```text
.
├── message_pusher_gui.py          # 图形界面入口，PyCharm 直接运行这个文件
├── message_pusher.py              # 命令行批量发送入口
├── message_sender.py              # MQTT/Kafka 发送逻辑
├── config_manager.py              # 配置和缓存读写
├── app_paths.py                   # 兼容源码运行、exe、app 的路径处理
├── build_exe.py                   # Windows 打包 exe
├── build_app.py                   # macOS 打包 app
├── message_pusher_config.json     # 配置文件
├── message_pusher_cache.json      # 上次发送缓存
├── requirements.txt               # Python 依赖
└── dist/message_pusher.app        # 已生成的 macOS app
```

## PyCharm 直接运行

先安装依赖：

```bash
pip install -r requirements.txt
```

然后在 PyCharm 里运行：

```text
message_pusher_gui.py
```

## 配置说明

主要配置在 `message_pusher_config.json`：

```json
{
  "push_target": "mqtt",
  "message_count": 10,
  "send_interval_seconds": 1
}
```

- `push_target`: 发送目标，支持 `mqtt` 或 `kafka`
- `message_count`: 命令行批量发送时的发送次数
- `send_interval_seconds`: 命令行批量发送时的发送间隔

MQTT 和 Kafka 的地址、Topic、账号密码等也都在这个配置文件里维护。

## macOS app

仓库里已经包含生成好的 macOS app：

```text
dist/message_pusher.app
```

双击运行前，确认同目录下有：

```text
dist/message_pusher_config.json
dist/message_pusher_cache.json
```

app 会读取 `dist` 目录下的配置文件。

如需重新打包，在 macOS 上运行：

```bash
python build_app.py
```

重新打包时，如果 `dist/message_pusher_config.json` 和 `dist/message_pusher_cache.json` 已经存在，脚本会保留原文件，不会用默认文件覆盖。

## Windows exe

先在 Windows 的 Python 环境里安装依赖：

```bash
pip install -r requirements.txt
```

在 Windows 上运行：

```bash
python build_exe.py
```

生成目录：

```text
dist/message_pusher/
```

里面会包含 exe 和配置文件。

exe 会读取自身同级目录下的：

```text
message_pusher_config.json
message_pusher_cache.json
```

重新打包时，如果这两个文件已经存在，脚本会保留原文件，不会用默认文件覆盖。

如果 exe 启动时报 `No module named 'kafka'`，说明打包用的 Python 环境缺少 `kafka-python`，或不是安装依赖的同一个解释器。请在 PyCharm 里确认 `build_exe.py` 使用的解释器已经安装 `requirements.txt`。

如果 exe 启动时报 `No module named 'kafka.protocol.schemas.resources'`，请重新运行最新版 `build_exe.py` 打包。脚本会强制收集 Kafka 的协议子模块和 schema 数据文件。

## 注意

- `build/` 是 PyInstaller 中间产物，不上传
- `dist/message_pusher/` 是普通可执行文件目录，不上传
- `dist/message_pusher.app` 是 macOS app，已上传
- 默认配置只包含本地示例地址，没有真实账号密码
