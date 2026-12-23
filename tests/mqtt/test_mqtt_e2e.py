"""Test MQTT bout-en-bout - exige un broker joignable sur MQTT_HOST:MQTT_PORT.

Skipe proprement si aucun broker n'est disponible (Docker/Mosquitto ou
amqtt local). Usage broker local : python scripts/validation/local_mqtt_broker.py
"""

import json
import os
import time

import pytest

paho = pytest.importorskip("paho.mqtt.client")

MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")  # 127.0.0.1 : "localhost" peut bloquer sur ::1
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC = "m2i2a/equipe09/test/e2e_probe"


def _broker_up() -> bool:
    c = paho.Client(paho.CallbackAPIVersion.VERSION2, client_id="probe-up")
    ok = []
    c.on_connect = lambda *a: ok.append(True)
    try:
        c.connect(MQTT_HOST, MQTT_PORT, 5)
        c.loop_start()
        time.sleep(1.5)
        c.loop_stop()
        c.disconnect()
    except Exception:
        return False
    return bool(ok)


pytestmark = pytest.mark.skipif(not _broker_up(), reason="pas de broker MQTT sur localhost:1883")


def test_pub_sub_roundtrip():
    received = []
    sub = paho.Client(paho.CallbackAPIVersion.VERSION2, client_id="probe-sub")
    sub.on_message = lambda c, u, m: received.append(m.payload.decode())
    sub.connect(MQTT_HOST, MQTT_PORT, 10)
    sub.subscribe(TOPIC, qos=1)
    sub.loop_start()
    time.sleep(1)

    pub = paho.Client(paho.CallbackAPIVersion.VERSION2, client_id="probe-pub")
    pub.connect(MQTT_HOST, MQTT_PORT, 10)
    pub.loop_start()  # requis pour wait_for_publish (reception du PUBACK)
    payload = json.dumps({"probe": "wp6", "ts": int(time.time())})
    pub.publish(TOPIC, payload, qos=1).wait_for_publish()
    time.sleep(2)
    pub.loop_stop()
    pub.disconnect()
    sub.loop_stop()
    sub.disconnect()

    assert payload in received, f"message non recu : {received}"
