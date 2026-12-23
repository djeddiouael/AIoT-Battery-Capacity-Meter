#!/usr/bin/env python3
"""
Test live de la securite MQTT Mosquitto - Equipe 09 (WP4).

Execute une batterie de tests reels contre le broker Mosquitto
demarre via `docker compose up -d mosquitto` dans fog/.

Couvre :
  A. Authentification   : anonyme refuse, mauvais mot de passe refuse,
                          utilisateur legitime accepte.
  B. ACL (least privilege) : publication jugee sur la LIVRAISON reelle
                          du message (un listener privilegie fog09
                          vérifie reception), souscription jugee sur
                          le code retour SUBACK.
  C. TLS (port 8883 conteneur, mappe 18883 sur l'hote) : connexion
                          avec CA de confiance, rejet mauvaise CA,
                          rejet plaintext sur le port TLS, rejet
                          mauvais identifiants sur TLS.

Usage :
  python scripts/wp4/test_mqtt_security_live.py [--host 127.0.0.1]

Sortie : lignes "PASS/FAIL <test_id> - description" + resume final.
Code retour : 0 si tous les tests passent, 1 sinon.
"""

import argparse
import ssl
import sys
import time
import uuid

import paho.mqtt.client as mqtt

BASE = "m2i2a/equipe09"
HOST_DEFAULT = "127.0.0.1"
PORT_PLAINTEXT = 1883
PORT_TLS = 18883  # hote -> conteneur 8883 (8883 exclu sur cet hote Windows)

CERTS = "fog/mosquitto/config/certs"

USERS = {
    "edge09": "EdgePass09!",
    "fog09": "FogPass09!",
    "dashboard09": "DashPass09!",
}

RESULTS = []


def record(test_id, desc, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    RESULTS.append((test_id, desc, ok, detail))
    print(f"{status} {test_id} - {desc}" + (f" [{detail}]" if detail else ""),
          flush=True)


def _ctx(use_tls, ca_certs, insecure=False):
    if not use_tls:
        return None
    ctx = ssl.create_default_context()
    if ca_certs:
        ctx.load_verify_locations(ca_certs)
    if insecure:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    else:
        ctx.check_hostname = False  # cert sans SAN ; le CA suffit pour le test
    return ctx


def make_client(user=None, pwd=None, use_tls=False, ca_certs=None,
                insecure=False):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                    client_id=f"sec-{uuid.uuid4().hex[:10]}")
    if user is not None:
        c.username_pw_set(user, pwd)
    ctx = _ctx(use_tls, ca_certs, insecure)
    if ctx is not None:
        c.tls_set_context(ctx)
    return c


def try_connect(host, port, username=None, password=None, use_tls=False,
                ca_certs=None, insecure=False, timeout=6):
    """Connexion MQTT. Retourne (connecte, rc_connack|None, client)."""
    rc_box = {"rc": None}
    c = make_client(username, password, use_tls, ca_certs, insecure)
    c.on_connect = lambda *a: rc_box.__setitem__("rc", a[3])
    try:
        c.connect(host, port, keepalive=10)
    except Exception as e:
        return False, f"EXC:{type(e).__name__}", c
    c.loop_start()
    deadline = time.time() + timeout
    while time.time() < deadline and not c.is_connected():
        time.sleep(0.05)
    connected = c.is_connected()
    c.loop_stop()
    c.disconnect()
    return connected, rc_box["rc"], c


def message_delivered(host, port, topic, payload="sectest"):
    """Un listener privilegie (fog09) ecoute `topic` pendant `window` s.
    Retourne True si au moins un message est recu."""
    got = {"msg": False}
    listener = make_client("fog09", USERS["fog09"])
    listener.on_message = lambda *a: got.__setitem__("msg", True)
    try:
        listener.connect(host, port, keepalive=10)
    except Exception:
        return False
    listener.loop_start()
    listener.subscribe(topic, qos=0)
    time.sleep(0.5)  # laisser le SUBACK passer

    pub = make_client()
    try:
        pub.connect(host, port, keepalive=10)
        pub.loop_start()
        pub.publish(topic, payload, qos=1)
        deadline = time.time() + 3
        while time.time() < deadline and not got["msg"]:
            time.sleep(0.05)
        pub.loop_stop()
        pub.disconnect()
    finally:
        listener.loop_stop()
        listener.disconnect()
    return got["msg"]


def pub_denied_by_broker(host, port, user, pwd, topic, use_tls=False,
                         ca_certs=None):
    """Publie en tant que `user` ; retourne True si le message est REFUSE
    (non delivre au listener privilegie)."""
    # reutilise message_delivered mais avec les credentials du publisher
    got = {"msg": False}
    listener = make_client("fog09", USERS["fog09"], use_tls, ca_certs)
    listener.on_message = lambda *a: got.__setitem__("msg", True)
    try:
        listener.connect(host, PORT_TLS if use_tls else port, keepalive=10)
    except Exception:
        return False
    listener.loop_start()
    listener.subscribe(topic, qos=0)
    time.sleep(0.5)

    ctx = _ctx(use_tls, ca_certs)
    pub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                      client_id=f"secpub-{uuid.uuid4().hex[:8]}")
    pub.username_pw_set(user, pwd)
    if ctx is not None:
        pub.tls_set_context(ctx)
    try:
        pub.connect(host, PORT_TLS if use_tls else port, keepalive=10)
        pub.loop_start()
        pub.publish(topic, f"sectest-{uuid.uuid4().hex[:6]}", qos=1)
        deadline = time.time() + 3
        while time.time() < deadline and not got["msg"]:
            time.sleep(0.05)
        pub.loop_stop()
        pub.disconnect()
    finally:
        listener.loop_stop()
        listener.disconnect()
    return not got["msg"]


def pub_allowed(host, port, user, pwd, topic, use_tls=False, ca_certs=None):
    """Publie ; retourne True si le message EST delivre (ACL autorise)."""
    return not pub_denied_by_broker(host, port, user, pwd, topic,
                                    use_tls, ca_certs)


def sub_receives(host, port, sub_user, sub_pwd, sub_topic, pub_topic,
                 pub_user, pub_pwd, use_tls=False, ca_certs=None, wait=3.0):
    """`sub_user` souscrit `sub_topic` (peut contenir wildcards),
    `pub_user` publie sur `pub_topic` (concret).
    Retourne True si le message est RECU par le souscripteur.
    (Mosquitto peut accorder le SUBACK mais filtrer la livraison selon
    l'ACL `read` — c'est la livraison qui fait foi.)"""
    got = {"msg": False}
    sub = make_client(sub_user, sub_pwd, use_tls, ca_certs)
    sub.on_message = lambda *a: got.__setitem__("msg", True)
    try:
        sub.connect(host, PORT_TLS if use_tls else port, keepalive=10)
    except Exception:
        return False
    sub.loop_start()
    sub.subscribe(sub_topic, qos=0)
    time.sleep(0.5)

    pub = make_client(pub_user, pub_pwd)
    try:
        pub.connect(host, port, keepalive=10)
        pub.loop_start()
        pub.publish(pub_topic, f"sectest-{uuid.uuid4().hex[:6]}", qos=1)
        deadline = time.time() + wait
        while time.time() < deadline and not got["msg"]:
            time.sleep(0.05)
        pub.loop_stop()
        pub.disconnect()
    finally:
        sub.loop_stop()
        sub.disconnect()
    return got["msg"]


def sub_allowed(host, port, user, pwd, topic, use_tls=False, ca_certs=None,
                insecure=False):
    """Souscrit ; retourne True si SUBACK accorde (code 0)."""
    granted = {"value": None}

    def on_subscribe(client, userdata, mid, reason_codes, properties):
        try:
            granted["value"] = reason_codes[0].value == 0
        except Exception:
            granted["value"] = int(reason_codes[0]) == 0

    c = make_client(user, pwd, use_tls, ca_certs, insecure)
    c.on_subscribe = on_subscribe
    try:
        port_eff = PORT_TLS if use_tls else port
        c.connect(host, port_eff, keepalive=10)
    except Exception:
        return False
    c.loop_start()
    c.subscribe(topic, qos=0)
    deadline = time.time() + 5
    while time.time() < deadline and granted["value"] is None:
        time.sleep(0.05)
    ok = granted["value"] is True
    c.loop_stop()
    c.disconnect()
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=HOST_DEFAULT)
    args = ap.parse_args()
    host = args.host
    ca = f"{CERTS}/ca.crt"

    print(f"=== Test securite MQTT live - broker {host}:{PORT_PLAINTEXT} (mqtt) "
          f"et {host}:{PORT_TLS} (mqtts) ===\n", flush=True)

    # ---------- A. Authentification ----------
    ok, rc, c = try_connect(host, PORT_PLAINTEXT)
    record("A1", "Connexion anonyme refusee (allow_anonymous false)", not ok,
           f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_PLAINTEXT, "edge09", "mauvais_mdp")
    record("A2", "Mot de passe incorrect refuse", not ok, f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_PLAINTEXT, "edge09", USERS["edge09"])
    record("A3", "edge09 + bon mot de passe accepte", ok, f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_PLAINTEXT, "inconnu", "peuimporte")
    record("A4", "Utilisateur inexistant refuse", not ok, f"rc={rc}")

    # ---------- B. ACL ----------
    T_EDGE = f"{BASE}/edge/telemetrie"
    T_FOG_SOH = f"{BASE}/fog/soh"
    T_FOG_CMD = f"{BASE}/fog/commande"
    T_EDGE_SUB = f"{BASE}/edge/#"
    T_FOG_SUB = f"{BASE}/fog/#"
    T_ALL_SUB = f"{BASE}/#"

    # edge09 : write edge/#, read fog/#
    record("B1", "edge09 publie edge/telemetrie (livre = autorise)",
           pub_allowed(host, PORT_PLAINTEXT, "edge09", USERS["edge09"], T_EDGE))
    record("B2", "edge09 publie fog/soh (non livre = refuse)",
           pub_denied_by_broker(host, PORT_PLAINTEXT, "edge09",
                                USERS["edge09"], T_FOG_SOH))
    record("B3", "edge09 souscrit fog/# (SUBACK 0 = autorise)",
           sub_allowed(host, PORT_PLAINTEXT, "edge09", USERS["edge09"],
                       T_FOG_SUB))
    # NB : Mosquitto accorde le SUBACK sur edge/# (write inclut le filtre)
    # mais filtre la LIVRAISON sans ACL read -> on teste la reception reelle.
    record("B4", "edge09 souscrit edge/# : message edge NON livre (ACL read)",
           not sub_receives(host, PORT_PLAINTEXT, "edge09", USERS["edge09"],
                            T_EDGE_SUB, T_EDGE, "fog09", USERS["fog09"]))

    # fog09 : readwrite sur tout
    record("B5", "fog09 publie fog/soh (livre = autorise)",
           pub_allowed(host, PORT_PLAINTEXT, "fog09", USERS["fog09"],
                       T_FOG_SOH))
    record("B6", "fog09 publie edge/telemetrie (livre = autorise)",
           pub_allowed(host, PORT_PLAINTEXT, "fog09", USERS["fog09"], T_EDGE))
    record("B7", "fog09 souscrit edge/# (autorise)",
           sub_allowed(host, PORT_PLAINTEXT, "fog09", USERS["fog09"],
                       T_EDGE_SUB))

    # dashboard09 : read tout + write fog/commande uniquement
    record("B8", "dashboard09 souscrit # (autorise)",
           sub_allowed(host, PORT_PLAINTEXT, "dashboard09",
                       USERS["dashboard09"], T_ALL_SUB))
    record("B9", "dashboard09 publie fog/commande (livre = autorise)",
           pub_allowed(host, PORT_PLAINTEXT, "dashboard09",
                       USERS["dashboard09"], T_FOG_CMD))
    record("B10", "dashboard09 publie edge/telemetrie (non livre = refuse)",
           pub_denied_by_broker(host, PORT_PLAINTEXT, "dashboard09",
                                USERS["dashboard09"], T_EDGE))
    record("B11", "Controle positif : dashboard09 lit edge/# et recoit "
           "le message de fog09 (delivery check operationnel)",
           sub_receives(host, PORT_PLAINTEXT, "dashboard09",
                        USERS["dashboard09"], T_EDGE_SUB, T_EDGE,
                        "fog09", USERS["fog09"]))

    # ---------- C. TLS ----------
    ok, rc, c = try_connect(host, PORT_TLS, "fog09", USERS["fog09"],
                            use_tls=True, ca_certs=ca)
    record("C1", "TLS + CA de confiance + credentials valides (accepte)", ok,
           f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_TLS, "fog09", USERS["fog09"],
                            use_tls=True, ca_certs=f"{CERTS}/server.crt")
    record("C2", "TLS + mauvaise CA (rejet)", not ok, f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_TLS, "fog09", USERS["fog09"],
                            use_tls=True, insecure=True)
    RESULTS.append(("C3", "TLS sans verification CA (CERT_NONE) - chiffrement "
                    "OK mais pair non authentifie", True,
                    f"connecte={ok} (limite documentee)"))
    print(f"INFO C3 - TLS CERT_NONE: connecte={ok} "
          f"(chiffrement actif, authentification du pair NON verifiee)",
          flush=True)

    ok, rc, c = try_connect(host, PORT_TLS, "fog09", "mauvais",
                            use_tls=True, ca_certs=ca)
    record("C4", "TLS + mauvais mot de passe (refuse)", not ok, f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_TLS, use_tls=True, ca_certs=ca)
    record("C5", "TLS anonyme (refuse)", not ok, f"rc={rc}")

    ok, rc, c = try_connect(host, PORT_TLS)
    record("C6", "Plaintext sur port TLS 8883 (refuse)", not ok, f"rc={rc}")

    record("C7", "TLS : fog09 publie fog/soh (livre = autorise)",
           pub_allowed(host, PORT_TLS, "fog09", USERS["fog09"], T_FOG_SOH,
                       use_tls=True, ca_certs=ca))
    record("C8", "TLS : edge09 publie fog/soh (non livre = refuse ACL)",
           pub_denied_by_broker(host, PORT_TLS, "edge09", USERS["edge09"],
                                T_FOG_SOH, use_tls=True, ca_certs=ca))

    # ---------- Resume ----------
    n_pass = sum(1 for r in RESULTS if r[2])
    n_fail = len(RESULTS) - n_pass
    print(f"\n=== RESUME : {n_pass}/{len(RESULTS)} PASS, {n_fail} FAIL ===",
          flush=True)
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
