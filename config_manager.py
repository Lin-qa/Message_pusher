import copy
import json
from pathlib import Path
from typing import Any

from app_paths import get_cache_file, get_config_file


DEFAULT_CONFIG: dict[str, Any] = {
    "push_target": "mqtt",
    "message_count": 10,
    "send_interval_seconds": 1,
    "message": {
        "name_prefix": "测试数据",
    },
    "kafka": {
        "bootstrap_servers": ["localhost:9092"],
        "topic": "test-topic",
        "key_prefix": "test-key",
        "retries": 3,
        "acks": "all",
        "send_timeout_seconds": 10,
    },
    "mqtt": {
        "host": "localhost",
        "port": 1883,
        "topic": "test/topic",
        "client_id": "python-message-pusher",
        "username": None,
        "password": None,
        "use_tls": False,
        "qos": 1,
        "retain": False,
        "keepalive": 60,
    },
}

DEFAULT_CACHE: dict[str, Any] = {
    "last_send_time": "",
    "last_target": "",
    "last_topic": "",
    "last_message": {},
    "last_result": "",
    "last_detail": "",
}


def _merge_default(default: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(default)

    for key, value in current.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_default(merged[key], value)
        else:
            merged[key] = value

    return merged


def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        data = copy.deepcopy(default)
        _write_json(path, data)
        return data

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return _merge_default(default, data)


def _write_json(path: Path, data: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def load_config() -> dict[str, Any]:
    return _read_json(get_config_file(), DEFAULT_CONFIG)


def save_config(config: dict[str, Any]) -> None:
    validate_config(config)
    _write_json(get_config_file(), config)


def load_cache() -> dict[str, Any]:
    return _read_json(get_cache_file(), DEFAULT_CACHE)


def save_cache(cache: dict[str, Any]) -> None:
    _write_json(get_cache_file(), _merge_default(DEFAULT_CACHE, cache))


def validate_config(config: dict[str, Any]) -> None:
    if config["push_target"] not in {"kafka", "mqtt"}:
        raise ValueError('push_target 只能是 "kafka" 或 "mqtt"')

    if int(config["message_count"]) < 1:
        raise ValueError("message_count 必须大于 0")

    if float(config["send_interval_seconds"]) < 0:
        raise ValueError("send_interval_seconds 不能小于 0")

    if not config["kafka"]["bootstrap_servers"]:
        raise ValueError("kafka.bootstrap_servers 不能为空")

    if not config["kafka"]["topic"]:
        raise ValueError("kafka.topic 不能为空")

    mqtt_config = config["mqtt"]
    if not mqtt_config["host"]:
        raise ValueError("mqtt.host 不能为空")

    if int(mqtt_config["port"]) < 1:
        raise ValueError("mqtt.port 必须大于 0")

    if not mqtt_config["topic"]:
        raise ValueError("mqtt.topic 不能为空")
