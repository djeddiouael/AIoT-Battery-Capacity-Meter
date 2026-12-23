import json
import logging
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("fog-service")

MQTT_HOST = os.getenv("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "fog09")
MQTT_PASS = os.getenv("MQTT_PASS", "FogPass09!")
MQTT_USE_TLS = os.getenv("MQTT_USE_TLS", "false").lower() == "true"
MQTT_CA_CERT = os.getenv("MQTT_CA_CERT", "/mosquitto/config/certs/ca.crt")

CLOUD_URL = os.getenv("CLOUD_URL", "http://localhost:8000").rstrip("/")
DB_PATH = os.getenv("DB_PATH", "/data/fog_battery.db")
MODEL_PATH = os.getenv("MODEL_PATH", "/models/model_fog.joblib")
SCENARIO = os.getenv("SCENARIO", "S2")
SYNC_INTERVAL_S = float(os.getenv("SYNC_INTERVAL_S", "5"))

TOPIC_PREFIX = "m2i2a/equipe09"
TOPIC_SUB = f"{TOPIC_PREFIX}/edge/#"
TOPIC_FOG_SOH = f"{TOPIC_PREFIX}/fog/soh"

db_lock = threading.Lock()
sync_wake = threading.Event()
fog_model = None


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode=WAL;

        CREATE TABLE IF NOT EXISTS telemetrie (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seq INTEGER,
            ts INTEGER,
            t_ms INTEGER,
            v REAL,
            i_ma REAL,
            t_c REAL,
            q_mah REAL,
            v_n REAL,
            i_n REAL,
            t_n REAL,
            etat TEXT,
            synced INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS etats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER,
            t_ms INTEGER,
            etat TEXT NOT NULL,
            cause TEXT,
            raw_json TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS fenetres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER,
            v_debut REAL,
            v_fin REAL,
            pente_mv_min REAL,
            i_moy_ma REAL,
            t_max_c REAL,
            raw_json TEXT,
            synced INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS resultats_soh (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER,
            source TEXT,
            scenario TEXT,
            capacite_mah REAL,
            soh_pct REAL,
            valide INTEGER,
            methode TEXT,
            raw_json TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()


def load_model_if_available():
    global fog_model
    if os.path.exists(MODEL_PATH):
        try:
            import joblib

            fog_model = joblib.load(MODEL_PATH)
            log.info("Modele Fog charge depuis %s", MODEL_PATH)
        except Exception as exc:
            log.warning("Impossible de charger le modele %s : %s", MODEL_PATH, exc)
    else:
        log.info("Aucun modele Fog trouve (%s). Mode relais/stockage actif.", MODEL_PATH)


def extract_features_canoniques(payload: dict) -> list[float] | None:
    """Extrait les 5 features canoniques (contrat WP6) avec retro-compatibilite.

    Cles canoniques : v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c.
    Aliases legacy du firmware Jalon 2 : i_moy (A -> mA), t_max (-> t_max_c).
    Retourne None si une feature obligatoire est absente ou invalide.
    """
    try:
        i_moy_ma = payload.get("i_moy_ma")
        if i_moy_ma is None and payload.get("i_moy") is not None:
            i_moy_ma = float(payload["i_moy"]) * 1000.0  # legacy : amperes
        t_max_c = payload.get("t_max_c")
        if t_max_c is None:
            t_max_c = payload.get("t_max")               # legacy : meme unite
        vals = [
            float(payload["v_debut"]),
            float(payload["v_fin"]),
            float(payload["pente_mv_min"]),
            float(i_moy_ma),
            float(t_max_c),
        ]
    except (KeyError, TypeError, ValueError):
        return None
    # garde-fous physiques elementaires
    if not (2.5 <= vals[0] <= 4.5 and 2.5 <= vals[1] <= 4.5 and 0.0 <= vals[3] <= 2000.0):
        return None
    return vals


def estimate_soh_fog(payload: dict) -> dict | None:
    """Estime le SoH sur le Fog si le modele WP6 est present, sinon None."""
    if fog_model is None:
        return None
    features = extract_features_canoniques(payload)
    if features is None:
        log.warning("Payload fenetre invalide pour l'inference Fog : %s", payload)
        return None
    try:
        soh_pred = float(fog_model.predict([features])[0])
        soh_pred = max(0.0, min(100.0, soh_pred))
        return {
            "ts": int(time.time()),
            "soh_pct": round(soh_pred, 2),
            "scenario": SCENARIO,
            "methode": "fog_ml",
            "etat_cellule": "saine" if soh_pred >= 80 else ("degradee" if soh_pred >= 50 else "morte"),
        }
    except Exception as exc:
        log.error("Erreur d'inference Fog : %s", exc)
        return None


def get_db_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def handle_telemetrie(conn: sqlite3.Connection, data: dict) -> None:
    norm = data.get("norm") or [None, None, None]
    v_n = norm[0] if len(norm) > 0 else None
    i_n = norm[1] if len(norm) > 1 else None
    t_n = norm[2] if len(norm) > 2 else None
    with db_lock:
        conn.execute(
            """
            INSERT INTO telemetrie (seq, ts, t_ms, v, i_ma, t_c, q_mah, v_n, i_n, t_n, etat)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("seq"),
                data.get("ts"),
                data.get("t_ms"),
                data.get("v"),
                data.get("i_ma"),
                data.get("t_c"),
                data.get("q_mah"),
                v_n,
                i_n,
                t_n,
                data.get("etat"),
            ),
        )
        conn.commit()


def handle_etat(conn: sqlite3.Connection, data: dict) -> None:
    with db_lock:
        conn.execute(
            "INSERT INTO etats (ts, t_ms, etat, cause, raw_json) VALUES (?, ?, ?, ?, ?)",
            (
                data.get("ts", int(time.time())),
                data.get("t_ms"),
                data.get("etat", "inconnu"),
                data.get("cause"),
                json.dumps(data),
            ),
        )
        conn.commit()


def handle_fenetre(conn: sqlite3.Connection, client: mqtt.Client, data: dict) -> None:
    # Normalisation canonique pour le stockage (aliases legacy acceptes)
    feats = extract_features_canoniques(data)
    i_moy_ma_db = feats[3] if feats else data.get("i_moy_ma")
    t_max_c_db = feats[4] if feats else data.get("t_max_c", data.get("t_max"))
    with db_lock:
        conn.execute(
            """
            INSERT INTO fenetres (ts, v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("ts", int(time.time())),
                data.get("v_debut"),
                data.get("v_fin"),
                data.get("pente_mv_min"),
                i_moy_ma_db,
                t_max_c_db,
                json.dumps(data),
            ),
        )
        conn.commit()

    # reveille la boucle de sync Cloud : inference S1 quasi immediate
    sync_wake.set()

    # Scenario S2 : inference sur le Fog
    if SCENARIO == "S2":
        res = estimate_soh_fog(data)
        if res:
            client.publish(TOPIC_FOG_SOH, json.dumps(res), qos=1, retain=False)
            with db_lock:
                conn.execute(
                    """
                    INSERT INTO resultats_soh (ts, source, scenario, soh_pct, methode, raw_json)
                    VALUES (?, 'fog', 'S2', ?, ?, ?)
                    """,
                    (res["ts"], res["soh_pct"], res["methode"], json.dumps(res)),
                )
                conn.commit()


def handle_edge_soh(conn: sqlite3.Connection, data: dict) -> None:
    with db_lock:
        conn.execute(
            """
            INSERT INTO resultats_soh (ts, source, scenario, capacite_mah, soh_pct, valide, methode, raw_json)
            VALUES (?, 'edge', ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("ts", int(time.time())),
                data.get("scenario", "S3"),
                data.get("capacite_mah"),
                data.get("soh_pct"),
                1 if data.get("valide") else 0,
                data.get("methode", "coulomb_ou_tinyml"),
                json.dumps(data),
            ),
        )
        conn.commit()


def cloud_sync_loop(conn: sqlite3.Connection, client: mqtt.Client) -> None:
    """Tampon hors-ligne : synchronise les mesures et fenetres vers l'API Cloud FastAPI."""
    while True:
        try:
            with db_lock:
                rows = conn.execute(
                    "SELECT id, seq, ts, t_ms, v, i_ma, t_c, q_mah, etat FROM telemetrie WHERE synced = 0 LIMIT 50"
                ).fetchall()

            if rows:
                payload = [dict(r) for r in rows]
                r = requests.post(f"{CLOUD_URL}/api/v1/mesures", json={"mesures": payload}, timeout=5)
                if r.status_code == 200:
                    ids = [(row["id"],) for row in rows]
                    with db_lock:
                        conn.executemany("UPDATE telemetrie SET synced = 1 WHERE id = ?", ids)
                        conn.commit()
                    log.info("Synchronise %d mesures vers le Cloud.", len(rows))

            with db_lock:
                fenetres = conn.execute(
                    "SELECT id, raw_json FROM fenetres WHERE synced = 0 LIMIT 10"
                ).fetchall()

            for f in fenetres:
                fdata = json.loads(f["raw_json"])
                r = requests.post(f"{CLOUD_URL}/api/v1/inference", json=fdata, timeout=5)
                if r.status_code == 200:
                    with db_lock:
                        conn.execute("UPDATE fenetres SET synced = 1 WHERE id = ?", (f["id"],))
                        conn.commit()
                    cloud_res = r.json()
                    if SCENARIO == "S1" and "soh_pct" in cloud_res:
                        client.publish(TOPIC_FOG_SOH, json.dumps(cloud_res), qos=1, retain=False)
                        log.info("Resultat Cloud S1 relaye sur %s", TOPIC_FOG_SOH)

        except requests.RequestException:
            # Cloud indisponible : les donnees restent en tampon dans SQLite
            pass
        except Exception as exc:
            log.error("Erreur boucle sync Cloud : %s", exc)

        # attente evenementielle : reveil immediat si une fenetre est arrivee,
        # sinon timeout periodique pour la telemetrie et le rattrapage
        sync_wake.wait(timeout=SYNC_INTERVAL_S)
        sync_wake.clear()


def main():
    conn = get_db_conn()
    init_db(conn)
    load_model_if_available()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="eq09-fog-service")
    client.username_pw_set(MQTT_USER, MQTT_PASS)

    if MQTT_USE_TLS and os.path.exists(MQTT_CA_CERT):
        client.tls_set(ca_certs=MQTT_CA_CERT)

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code == 0:
            log.info("Connecte au broker MQTT (%s:%d)", MQTT_HOST, MQTT_PORT)
            c.subscribe(TOPIC_SUB, qos=1)
            log.info("Abonne a %s (QoS 1)", TOPIC_SUB)
        else:
            log.error("Echec connexion MQTT : code=%s", reason_code)

    def on_message(c, userdata, msg):
        try:
            data = json.loads(msg.payload.decode("utf-8"))
        except Exception as exc:
            log.warning("Payload JSON invalide sur %s : %s", msg.topic, exc)
            return

        if msg.topic.endswith("/telemetrie"):
            handle_telemetrie(conn, data)
        elif msg.topic.endswith("/etat"):
            handle_etat(conn, data)
        elif msg.topic.endswith("/fenetre"):
            handle_fenetre(conn, c, data)
        elif msg.topic.endswith("/soh"):
            handle_edge_soh(conn, data)

    client.on_connect = on_connect
    client.on_message = on_message

    sync_thread = threading.Thread(target=cloud_sync_loop, args=(conn, client), daemon=True)
    sync_thread.start()

    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            client.loop_forever()
        except Exception as exc:
            log.warning("Reconnexion MQTT dans 3s (%s)", exc)
            time.sleep(3)


if __name__ == "__main__":
    main()
