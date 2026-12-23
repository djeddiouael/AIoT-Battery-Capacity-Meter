"""WP7 - Banc de mesure comparatif des scenarios S1/S2/S3.

Mesure sur la chaine reelle (broker MQTT + fog_service + API Cloud) :
- latence de bout en bout (publication fenetre -> reception fog/soh),
- volume reseau MQTT par topic (octets/min),
- robustesse : coupure broker pendant N messages puis reprise.

Sortie : ai/results/wp7/bench_{scenario}.csv + bench_robustness.csv
Usage : python scripts/wp7/run_bench.py [--n 15] [--quick]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "ai" / "results" / "wp7"
BROKER = ROOT / "scripts" / "validation" / "local_mqtt_broker.py"
FOG = ROOT / "fog" / "fog_service" / "fog_service.py"
PREFIX = "m2i2a/equipe09"

PY = sys.executable


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def start_proc(name: str, cmd: list[str], env: dict | None = None,
               cwd: Path | None = None) -> subprocess.Popen:
    e = os.environ.copy()
    if env:
        e.update(env)
    p = subprocess.Popen(cmd, env=e, cwd=str(cwd or ROOT),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log(f"start {name} (pid {p.pid})")
    return p


def stop_proc(p: subprocess.Popen | None) -> None:
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
        log(f"stop pid {p.pid}")


def wait_health(url: str, timeout: float = 20.0) -> bool:
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if urllib.request.urlopen(url, timeout=1).status == 200:
                return True
        except Exception:
            time.sleep(0.4)
    return False


def make_client(cid: str) -> mqtt.Client:
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid)
    return c


def wait_subscribed(c: mqtt.Client, timeout: float = 5.0) -> None:
    t0 = time.time()
    while not c.is_connected() and time.time() - t0 < timeout:
        time.sleep(0.05)


class LatencyBench:
    """Mesure latence publish(fenetre) -> reception(fog/soh), appariement FIFO."""

    def __init__(self, n: int, interval: float):
        self.n = n
        self.interval = interval
        self.send_ts: list[float] = []
        self.recv_ts: list[float] = []
        self.topic_bytes: dict[str, int] = {}
        self._stop = False

    def subscriber(self) -> mqtt.Client:
        c = make_client("wp7-bench-sub")
        self._sub_ready = threading.Event()
        c.on_connect = lambda *a: c.subscribe(f"{PREFIX}/#", qos=1)
        c.on_subscribe = lambda *a: self._sub_ready.set()

        def on_msg(cl, ud, msg):
            self.topic_bytes[msg.topic] = self.topic_bytes.get(msg.topic, 0) + len(msg.payload)
            if msg.topic == f"{PREFIX}/fog/soh":
                self.recv_ts.append(time.perf_counter())

        c.on_message = on_msg
        c.connect("127.0.0.1", 1883, 30)
        c.loop_start()
        return c

    def publisher(self) -> mqtt.Client:
        c = make_client("wp7-bench-pub")
        c.connect("127.0.0.1", 1883, 30)
        c.loop_start()
        return c

    def fenetre(self, i: int) -> dict:
        return {
            "bench_seq": i,
            "ts": int(time.time()),
            "v_debut": 4.12, "v_fin": 4.05, "pente_mv_min": -11.2,
            "i_moy_ma": 550.0, "t_max_c": 28.0,
        }

    def run(self, scenario: str, duration_hint: float) -> list[dict]:
        sub = self.subscriber()
        pub = self.publisher()
        # attendre le SUBACK : sans cela la 1re reponse peut etre perdue
        # et decaler tout l'appariement FIFO d'un intervalle
        self._sub_ready.wait(timeout=5.0)
        time.sleep(0.5)
        t_start = time.perf_counter()
        self.send_ts, self.recv_ts = [], []
        self.topic_bytes = {}

        for i in range(self.n):
            payload = json.dumps(self.fenetre(i))
            self.send_ts.append(time.perf_counter())
            try:
                pub.publish(f"{PREFIX}/edge/fenetre", payload, qos=1).wait_for_publish(timeout=3)
            except Exception:
                log(f"  publish {i} echoue (broker down ?)")
            if i < self.n - 1:
                time.sleep(self.interval)

        # attendre que toutes les reponses arrivent (S1 : sync loop 5s)
        deadline = time.perf_counter() + duration_hint
        while len(self.recv_ts) < self.n and time.perf_counter() < deadline:
            time.sleep(0.2)
        elapsed = time.perf_counter() - t_start
        # drain
        time.sleep(0.5)

        rows = []
        for i in range(min(len(self.send_ts), len(self.recv_ts))):
            rows.append({
                "scenario": scenario, "metric": "latency_e2e_ms",
                "value": round((self.recv_ts[i] - self.send_ts[i]) * 1000, 2),
                "seq": i,
            })
        # volume reseau : octets/min par topic
        for topic, nbytes in self.topic_bytes.items():
            rows.append({
                "scenario": scenario, "metric": f"net_bytes_{topic.split('/')[-1]}",
                "value": round(nbytes / elapsed * 60, 1), "seq": -1,
            })
        sub.loop_stop(); sub.disconnect()
        pub.loop_stop(); pub.disconnect()
        return rows


def bench_s3(n: int, interval: float) -> list[dict]:
    """S3 : inference locale Edge + publication edge/soh. Latence = inference + MQTT."""
    sub = make_client("wp7-bench-s3-sub")
    arrivals: list[float] = []
    pub_lat: list[float] = []
    nbytes = [0]

    sub.on_connect = lambda *a: sub.subscribe(f"{PREFIX}/edge/soh", qos=1)
    sub.on_message = lambda cl, ud, m: (arrivals.append(time.perf_counter()),
                                        nbytes.__setitem__(0, nbytes[0] + len(m.payload)))
    sub.connect("127.0.0.1", 1883, 30)
    sub.loop_start()

    pub = make_client("wp7-bench-s3-pub")
    pub.connect("127.0.0.1", 1883, 30)
    pub.loop_start()
    time.sleep(1.0)

    t_start = time.perf_counter()
    for i in range(n):
        payload = json.dumps({
            "bench_seq": i, "ts": int(time.time()),
            "capacite_mah": 3200.0, "soh_pct": 66.7, "valide": True,
            "scenario": "S3", "methode": "tinyml_int8",
        })
        t0 = time.perf_counter()
        info = pub.publish(f"{PREFIX}/edge/soh", payload, qos=1)
        info.wait_for_publish(timeout=3)
        pub_lat.append((time.perf_counter() - t0) * 1000)
        if i < n - 1:
            time.sleep(interval)
    time.sleep(1.0)
    elapsed = time.perf_counter() - t_start

    rows = []
    # latence boucle locale MQTT (publish -> delivery au subscriber)
    # arrivals alignes sur les publications (1 msg/par publication)
    sub_send = []  # on ne peut pas apparier exactement ; on utilise pub_lat + deltas
    for i, lat in enumerate(pub_lat):
        rows.append({"scenario": "S3", "metric": "latency_puback_ms",
                     "value": round(lat, 2), "seq": i})
    # inference edge mesuree ailleurs (Wokwi 2317 us) - ajoutee a l'analyse
    rows.append({"scenario": "S3", "metric": "net_bytes_soh",
                 "value": round(nbytes[0] / elapsed * 60, 1), "seq": -1})
    rows.append({"scenario": "S3", "metric": "arrivals", "value": len(arrivals), "seq": -1})
    sub.loop_stop(); sub.disconnect()
    pub.loop_stop(); pub.disconnect()
    return rows


def robustness_test() -> list[dict]:
    """Coupure broker ~12 s pendant publication, puis reprise. Mesure recuperation."""
    rows = []
    # etat initial : fog S2 doit tourner (lance par l'appelant)
    probe = make_client("wp7-rob-sub")
    got = []
    probe.on_connect = lambda *a: probe.subscribe(f"{PREFIX}/fog/soh", qos=1)
    probe.on_message = lambda cl, ud, m: got.append(time.perf_counter())
    probe.connect("127.0.0.1", 1883, 30)
    probe.loop_start()
    time.sleep(0.8)

    pub = make_client("wp7-rob-pub")
    pub.connect("127.0.0.1", 1883, 30)
    pub.loop_start()
    time.sleep(0.5)

    def send_fenetre(i: int) -> bool:
        try:
            pub.publish(f"{PREFIX}/edge/fenetre",
                        json.dumps({"ts": int(time.time()), "bench_seq": i,
                                    "v_debut": 4.1, "v_fin": 4.0,
                                    "pente_mv_min": -10.0, "i_moy_ma": 500.0,
                                    "t_max_c": 27.0}), qos=1).wait_for_publish(timeout=2)
            return True
        except Exception:
            return False

    # 3 messages OK
    ok_before = sum(send_fenetre(i) for i in range(3))
    time.sleep(1.0)
    n_before = len(got)

    # SIGNALER l'arret du broker au PID fournie via env ROB_BROKER_PID
    broker_pid = int(os.environ.get("ROB_BROKER_PID", "0"))
    t_cut = time.perf_counter()
    if broker_pid:
        os.kill(broker_pid, signal.SIGTERM)
    rows.append({"scenario": "robustness", "metric": "broker_killed", "value": 1, "seq": -1})

    # publier pendant la coupure (file d'attente client paho)
    queued = 0
    for i in range(5):
        try:
            pub.publish(f"{PREFIX}/edge/fenetre",
                        json.dumps({"ts": int(time.time()), "bench_seq": 100 + i,
                                    "v_debut": 4.1, "v_fin": 4.0,
                                    "pente_mv_min": -10.0, "i_moy_ma": 500.0,
                                    "t_max_c": 27.0}), qos=1)
            queued += 1
        except Exception:
            pass
        time.sleep(0.5)
    rows.append({"scenario": "robustness", "metric": "msgs_published_during_cut", "value": queued, "seq": -1})

    # attendre puis redemarrer le broker
    time.sleep(8.0)
    broker = start_proc("broker(restart)", [PY, str(BROKER)])
    os.environ["ROB_BROKER_PID"] = str(broker.pid)
    t_restart = time.perf_counter()

    # attendre la reprise : nouveaux fog/soh
    deadline = time.perf_counter() + 30
    n_at_restart = len(got)
    while len(got) < n_at_restart + queued + ok_before and time.perf_counter() < deadline:
        time.sleep(0.3)
    recover_s = time.perf_counter() - t_restart
    rows.append({"scenario": "robustness", "metric": "recovery_time_s",
                 "value": round(recover_s, 2), "seq": -1})
    rows.append({"scenario": "robustness", "metric": "soh_received_after_recovery",
                 "value": len(got) - n_before, "seq": -1})
    rows.append({"scenario": "robustness", "metric": "soh_received_before_cut",
                 "value": n_before, "seq": -1})

    probe.loop_stop(); probe.disconnect()
    pub.loop_stop(); pub.disconnect()
    return rows, broker


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scenario", "metric", "value", "seq"])
        w.writeheader()
        w.writerows(rows)


def fog_env(scenario: str, db: Path) -> dict:
    return {
        "SCENARIO": scenario,
        "MQTT_HOST": "127.0.0.1", "MQTT_PORT": "1883",
        "MQTT_USER": "fog09", "MQTT_PASS": "FogPass09!",
        "MQTT_USE_TLS": "false",
        "CLOUD_URL": "http://127.0.0.1:8000",
        "DB_PATH": str(db),
        "MODEL_PATH": str(ROOT / "fog" / "models" / "model_fog.joblib"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--quick", action="store_true", help="n=8, interval=1.5")
    args = ap.parse_args()
    n = 8 if args.quick else args.n
    interval = 1.5 if args.quick else args.interval

    all_rows: list[dict] = []
    procs: list[subprocess.Popen] = []
    try:
        broker = start_proc("broker", [PY, str(BROKER)])
        procs.append(broker)
        time.sleep(2.5)
        os.environ["ROB_BROKER_PID"] = str(broker.pid)

        cloud = start_proc("cloud", [PY, "-m", "uvicorn", "cloud.app:app",
                                      "--host", "127.0.0.1", "--port", "8000"])
        procs.append(cloud)
        assert wait_health("http://127.0.0.1:8000/health"), "cloud API ne repond pas"

        for scenario, wait_s in [("S2", 8.0), ("S1", 12.0)]:
            db = OUT_DIR / f"fog_bench_{scenario}.db"
            fog = start_proc(f"fog-{scenario}", [PY, str(FOG)], env=fog_env(scenario, db))
            procs.append(fog)
            time.sleep(6.0)  # init db + import sklearn + load model + subscribe
            log(f"=== bench {scenario} : {n} fenetres, interval {interval}s ===")
            rows = LatencyBench(n, interval).run(scenario, duration_hint=wait_s + 5)
            all_rows += rows
            write_csv(OUT_DIR / f"bench_{scenario}.csv", rows)
            stop_proc(fog); procs.remove(fog)
            time.sleep(1.0)

        # S3 : edge/soh publish path (fog S2 actif pour la reception/stockage)
        db = OUT_DIR / "fog_bench_S3.db"
        fog = start_proc("fog-S3", [PY, str(FOG)], env=fog_env("S2", db))
        procs.append(fog)
        time.sleep(6.0)
        log(f"=== bench S3 : {n} edge/soh ===")
        rows = bench_s3(n, interval)
        all_rows += rows
        write_csv(OUT_DIR / "bench_S3.csv", rows)
        stop_proc(fog); procs.remove(fog)
        time.sleep(1.0)

        # Robustesse : fog S2 + coupure broker
        fog = start_proc("fog-rob", [PY, str(FOG)], env=fog_env("S2", OUT_DIR / "fog_bench_rob.db"))
        procs.append(fog)
        time.sleep(6.0)
        log("=== test robustesse : coupure broker ===")
        rows, new_broker = robustness_test()
        all_rows += rows
        write_csv(OUT_DIR / "bench_robustness.csv", rows)
        procs.append(new_broker)
        stop_proc(fog); procs.remove(fog)
        stop_proc(new_broker); procs.remove(new_broker)

        write_csv(OUT_DIR / "bench_all.csv", all_rows)
        log(f"Termine -> {OUT_DIR}/bench_all.csv ({len(all_rows)} lignes)")
    finally:
        for p in procs:
            stop_proc(p)


if __name__ == "__main__":
    main()
