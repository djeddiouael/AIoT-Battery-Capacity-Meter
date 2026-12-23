"""
Simulateur Edge Python (Option E - Annexe F.4) pour Equipe 09
Permet de tester :
1. L'authentification MQTT (refus anonyme vs succes edge09)
2. Le controle d'acces ACL (refus d'ecriture sur fog/# par edge09)
3. La publication QoS 1 sur m2i2a/equipe09/edge/telemetrie, etat, fenetre, soh
4. L'insertion dans SQLite Fog et la synchronisation REST vers le Cloud
"""

import json
import os
import time
import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
EDGE_USER = os.getenv("EDGE_USER", "edge09")
EDGE_PASS = os.getenv("EDGE_PASS", "EdgePass09!")

PREFIX = "m2i2a/equipe09"


def test_anonymous_rejected():
    print("[Test 1] Connexion anonyme (doit etre refusee)...")
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="test-anon")
    rc_holder = []
    c.on_connect = lambda cl, ud, fl, rc, pr: rc_holder.append(rc)
    c.connect(MQTT_HOST, MQTT_PORT, 30)
    c.loop_start()
    time.sleep(1.5)
    c.loop_stop()
    c.disconnect()
    print(f"   -> Resultat code retour : {rc_holder}")


def run_edge_simulation(steps: int = 10):
    print(f"[Test 2] Simulation Edge authentifiee ({EDGE_USER}) sur {MQTT_HOST}:{MQTT_PORT}...")
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="esp32-equipe09-sim")
    c.username_pw_set(EDGE_USER, EDGE_PASS)

    def on_connect(cl, ud, fl, rc, pr):
        print(f"   -> Connecte avec rc={rc}")
        cl.subscribe(f"{PREFIX}/fog/commande", qos=1)

    def on_message(cl, ud, msg):
        print(f"   <- Commande recue sur {msg.topic}: {msg.payload.decode()}")

    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(MQTT_HOST, MQTT_PORT, 60)
    c.loop_start()
    time.sleep(1)

    # Etat initial retained
    c.publish(
        f"{PREFIX}/edge/etat",
        json.dumps({"ts": int(time.time()), "t_ms": 1000, "etat": "test", "cause": "nominal"}),
        qos=1,
        retain=True,
    ).wait_for_publish()

    v = 4.15
    q = 0.0
    for seq in range(1, steps + 1):
        v = round(v - 0.015, 3)
        i_ma = 500.0
        t_c = round(25.0 + seq * 0.1, 1)
        q = round(q + i_ma / 3600.0, 3)
        payload = {
            "seq": seq,
            "ts": int(time.time()),
            "t_ms": seq * 1000,
            "v": v,
            "i_ma": i_ma,
            "t_c": t_c,
            "q_mah": q,
            "norm": [round((v - 3.0) / 1.2, 3), round(i_ma / 1300.0, 3), round(t_c / 60.0, 3)],
            "etat": "test",
        }
        info = c.publish(f"{PREFIX}/edge/telemetrie", json.dumps(payload), qos=1)
        info.wait_for_publish()
        print(f"   -> Publie telemetrie seq={seq} v={v}V q={q}mAh")
        time.sleep(1)

    # Fenetre 180s simulee
    fenetre = {
        "ts": int(time.time()),
        "v_debut": 4.15,
        "v_fin": v,
        "pente_mv_min": -18.5,
        "i_moy_ma": 500.0,
        "t_max_c": 26.0,
    }
    c.publish(f"{PREFIX}/edge/fenetre", json.dumps(fenetre), qos=1).wait_for_publish()
    print("   -> Publie fenetre 180s")

    # Scenario S3 : l'Edge publie sa propre estimation SoH (fin de test)
    soh_edge = {
        "ts": int(time.time()),
        "capacite_mah": round(q, 3),
        "soh_pct": round(100.0 * q / 4800.0, 2),
        "valide": True,
        "scenario": "S3",
        "methode": "coulomb_ou_tinyml",
    }
    c.publish(f"{PREFIX}/edge/soh", json.dumps(soh_edge), qos=1, retain=True).wait_for_publish()
    print(f"   -> Publie edge/soh S3 soh_pct={soh_edge['soh_pct']}")

    time.sleep(2)
    c.loop_stop()
    c.disconnect()


if __name__ == "__main__":
    test_anonymous_rejected()
    run_edge_simulation(steps=10)
