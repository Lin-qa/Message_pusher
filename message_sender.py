import json
import ssl
import time
from datetime import datetime
from typing import Any, Callable, Optional


def build_default_message(index: int, config: dict[str, Any]) -> dict[str, Any]:
    message_config = config["message"]

    return {
        "id": index,
        "name": f"{message_config['name_prefix']}{index}",
        "timestamp": int(time.time()),
    }


def get_topic(target: str, config: dict[str, Any]) -> str:
    if target == "kafka":
        return config["kafka"]["topic"]
    if target == "mqtt":
        return config["mqtt"]["topic"]
    raise ValueError('发送类型只能是 "kafka" 或 "mqtt"')


def send_once(target: str, message: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    if target == "kafka":
        return _send_kafka(message, config)
    if target == "mqtt":
        return _send_mqtt(message, config)
    raise ValueError('发送类型只能是 "kafka" 或 "mqtt"')


def send_default_messages(
    config: dict[str, Any],
    progress_callback: Optional[Callable[[str], None]] = None,
) -> None:
    target = config["push_target"]

    for index in range(1, config["message_count"] + 1):
        message = build_default_message(index, config)
        result = send_once(target, message, config)

        if progress_callback:
            progress_callback(result["detail"])
        else:
            print(result["detail"])

        time.sleep(config["send_interval_seconds"])


def build_cache(target: str, message: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    return {
        "last_send_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_target": target,
        "last_topic": result["topic"],
        "last_message": message,
        "last_result": "success" if result["success"] else "failed",
        "last_detail": result["detail"],
    }


def _send_kafka(message: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    from kafka import KafkaProducer

    kafka_config = config["kafka"]
    producer = KafkaProducer(
        bootstrap_servers=kafka_config["bootstrap_servers"],
        value_serializer=lambda value: json.dumps(value, ensure_ascii=False).encode("utf-8"),
        key_serializer=lambda key: key.encode("utf-8") if key else None,
        retries=kafka_config["retries"],
        acks=kafka_config["acks"],
    )

    try:
        key = f"{kafka_config['key_prefix']}-{int(time.time())}"
        future = producer.send(kafka_config["topic"], key=key, value=message)
        record = future.get(timeout=kafka_config["send_timeout_seconds"])
        detail = (
            f"Kafka发送成功 topic={record.topic}, "
            f"partition={record.partition}, offset={record.offset}"
        )

        return {
            "success": True,
            "topic": record.topic,
            "detail": detail,
        }
    finally:
        producer.flush()
        producer.close()


def _send_mqtt(message: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    import paho.mqtt.client as mqtt

    mqtt_config = config["mqtt"]
    client = mqtt.Client(client_id=mqtt_config["client_id"])

    if mqtt_config["username"] and mqtt_config["password"]:
        client.username_pw_set(mqtt_config["username"], mqtt_config["password"])

    if mqtt_config["use_tls"]:
        client.tls_set(cert_reqs=ssl.CERT_REQUIRED)

    client.connect(
        mqtt_config["host"],
        mqtt_config["port"],
        keepalive=mqtt_config["keepalive"],
    )

    try:
        client.loop_start()
        payload = json.dumps(message, ensure_ascii=False)
        result = client.publish(
            topic=mqtt_config["topic"],
            payload=payload,
            qos=mqtt_config["qos"],
            retain=mqtt_config["retain"],
        )
        result.wait_for_publish()

        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            return {
                "success": False,
                "topic": mqtt_config["topic"],
                "detail": f"MQTT发送失败 rc={result.rc}",
            }

        return {
            "success": True,
            "topic": mqtt_config["topic"],
            "detail": f"MQTT发送成功 topic={mqtt_config['topic']}",
        }
    finally:
        client.loop_stop()
        client.disconnect()
