# mqtt_client.py
import os
import json
import logging
import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

# ถ้าไม่ได้ตั้งใน .env ให้ใช้ 127.0.0.1 (เครื่องตัวเอง)
MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = 60

_client = None  # เก็บ client global ไว้ใช้ซ้ำ


def _get_client():
    """คืน mqtt.Client ที่ต่ออยู่แล้ว
    ถ้ายังไม่ต่อจะลอง connect ครั้งแรก
    ถ้า connect ไม่ได้ -> คืน None (ไม่ทำให้แอปล่ม)
    """
    global _client

    if _client is not None:
        return _client

    c = mqtt.Client(client_id="parking-broker")

    try:
        c.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        c.loop_start()
        _client = c
        logger.info("Connected to MQTT broker %s:%s", MQTT_HOST, MQTT_PORT)
        return _client
    except Exception as e:
        logger.warning("MQTT connect failed to %s:%s -> %s", MQTT_HOST, MQTT_PORT, e)
        _client = None
        return None


def open_gate(topic: str, duration: int = 3) -> bool:
    """สั่งเปิดไม้กั้นผ่าน MQTT
    ถ้า MQTT ต่อไม่ได้ -> return False เฉย ๆ
    """
    payload = {
        "action": "open_once",
        "duration": int(duration),
    }

    client = _get_client()
    if client is None:
        logger.warning("MQTT not connected, skip publish to %s payload=%s", topic, payload)
        return False

    try:
        info = client.publish(topic, json.dumps(payload), qos=1, retain=False)
        logger.info("MQTT publish to %s: %s", topic, payload)
        return True
    except Exception as e:
        logger.error("MQTT publish error to %s: %s", topic, e)
        return False
