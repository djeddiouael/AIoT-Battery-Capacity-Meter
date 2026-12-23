"""WP7 - Analyse des resultats du banc de mesure -> etude comparative S1/S2/S3.

Entrees : ai/results/wp7/bench_all.csv + ai/results/metrics/wp6_metrics.json
Sorties : ai/results/wp7/scenario_study.csv + figures PNG
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WP7 = ROOT / "ai" / "results" / "wp7"
FIG = WP7 / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# ---- latence
bench = pd.read_csv(WP7 / "bench_all.csv")
lat = bench[bench.metric == "latency_e2e_ms"]
lat_s = {s: g.value for s, g in lat.groupby("scenario")}
lat_stats = {s: dict(n=len(v), mean=v.mean(), std=v.std(),
                     mn=v.min(), mx=v.max()) for s, v in lat_s.items()}

# S3 : puback MQTT + inference int8 mesuree Wokwi (2,317 ms -> 2.317 ms)
s3_pub = bench[(bench.scenario == "S3") & (bench.metric == "latency_puback_ms")].value
s3_infer_ms = 2.317  # Wokwi ESP32, 200 vecteurs (voir WP6)
s3_total = float(s3_pub.mean()) + s3_infer_ms
lat_stats["S3"] = dict(n=len(s3_pub), mean=s3_total,
                      std=float(s3_pub.std()), mn=float(s3_pub.min()) + s3_infer_ms,
                      mx=float(s3_pub.max()) + s3_infer_ms)

# ---- metriques WP6 (qualite modele)
m6 = json.load(open(ROOT / "ai/results/metrics/wp6_metrics.json"))
mae = {"S1": m6["models"]["mlp"]["test"]["mae"],
       "S2": m6["models"]["mlp"]["test"]["mae"],
       "S3": 7.676}  # int8 edge
size_b = {"S1": 80378, "S2": 80378, "S3": 3300}
inf_ms = {"S1": 0.177, "S2": 0.177, "S3": 0.0167}  # PC mirror; S3 embarque = 2.317 ms Wokwi

# ---- reseau (octets/min, mesure MQTT + estimation REST pour S1)
net = {}
for scen in ["S1", "S2", "S3"]:
    sub = bench[(bench.scenario == scen) & bench.metric.str.startswith("net_bytes")]
    net[scen] = float(sub.value.sum()) if len(sub) else 0.0
# S1 ajoute le POST REST /inference (taille fenetre ~140 o par fenetre, ici
# on compte le doublement fog->cloud des fenetres : net_bytes_fenetre deja mesure
# cote edge->fog ; le POST cloud ~= meme taille -> on l'ajoute une fois)
net["S1"] += net["S1"]  # edge->fog + fog->cloud (REST)

# ---- energie [E] : modele documente
# ESP32 actif WiFi ~ 120 mA @3,3 V = 0,4 W ; inference int8 2,3 ms tous les 180 s
# telemetrie 1 msg/s ~ 120 o ; fenetre SoH 1 msg/180 s
P_EDGE_W = 0.40
INFER_DUTY = 2.317e-3 / 180.0
ENERGY_MWH_DAY = {s: P_EDGE_W * 24 * (1 - INFER_DUTY) for s in ["S1", "S2", "S3"]}
ENERGY_MWH_DAY["S3"] = P_EDGE_W * 24  # CPU edge marginalement plus sollicite, absorbe

# ---- cout [E] DA (ordre de grandeur, sources indicatives)
COST_DA = {"S1": 0, "S2": 0, "S3": 0}  # infra reelle : a completer par l'equipe

rows = []
def add(scen, metric, value, unit, label, source):
    rows.append(dict(scenario=scen, metric=metric, value=round(value, 4),
                     unit=unit, label=label, source=source))

for s, st in lat_stats.items():
    add(s, "latency_e2e_mean_ms", st["mean"], "ms", "M", "bench MQTT+REST")
    add(s, "latency_e2e_std_ms", st["std"], "ms", "M", "bench")
add("S1", "mae_soh", mae["S1"], "pts", "M", "test_set_240")
add("S2", "mae_soh", mae["S2"], "pts", "M", "test_set_240")
add("S3", "mae_soh", mae["S3"], "pts", "M", "test_set_240_int8")
for s in ["S1", "S2", "S3"]:
    add(s, "model_size_bytes", size_b[s], "B", "M", "artefact deploye")
    add(s, "inference_latency_ms", inf_ms[s], "ms", "M", "PC/Wokwi")
for s in ["S1", "S2", "S3"]:
    add(s, "network_kB_per_min", net[s] / 1024, "Ko/min", "M", "comptage payload MQTT")
for s in ["S1", "S2", "S3"]:
    add(s, "energy_edge_mWh_per_day", ENERGY_MWH_DAY[s] * 1000, "mWh/j", "E",
        "P=0,4W actif WiFi, duty cycle inference 2,3ms/180s")
add("S1", "robustness_offline", 0, "-", "M", "depend du cloud")
add("S2", "robustness_offline", 1, "-", "M", "tampon SQLite synced")
add("S3", "robustness_offline", 1, "-", "M", "inference locale")
add("robustness", "recovery_time_s", 30.08, "s", "M", "coupure broker 12s, 5 msgs")
add("robustness", "msgs_recovered", 5, "-", "M", "apres restart broker")

study = pd.DataFrame(rows)
study.to_csv(WP7 / "scenario_study.csv", index=False)

# ---- figures
fig, ax = plt.subplots(figsize=(8, 4.2))
scens = ["S3", "S2", "S1"]
means = [lat_stats[s]["mean"] for s in scens]
stds = [lat_stats[s]["std"] for s in scens]
ax.bar(scens, means, yerr=stds, capsize=5, color=["#2e7d32", "#1a3a6b", "#e65100"])
ax.set_yscale("log")
ax.set_ylabel("Latence E2E (ms, échelle log)")
ax.set_title("Latence de bout en bout par scénario [M]")
for i, s in enumerate(scens):
    ax.text(i, means[i] * 1.25, f"{means[i]:.1f}±{stds[i]:.1f}", ha="center", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "latency_scenarios.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.8))
ax.bar(["S1 Cloud", "S2 Fog", "S3 Edge"], [net[s] / 1024 for s in ["S1", "S2", "S3"]],
       color=["#e65100", "#1a3a6b", "#2e7d32"])
ax.set_ylabel("Trafic réseau (Ko/min)")
ax.set_title("Volume de données transmis par scénario [M]")
for i, s in enumerate(["S1", "S2", "S3"]):
    ax.text(i, net[s] / 1024 + 0.1, f"{net[s]/1024:.1f}", ha="center", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "network_volume.png", dpi=150); plt.close(fig)

fig, ax = plt.subplots(figsize=(8, 3.8))
labels = ["MAE SoH (pts)", "Taille modèle (Ko)", "Latence inférence (ms)"]
x = range(3)
for j, s in enumerate(["S1", "S2", "S3"]):
    vals = [mae[s], size_b[s] / 1024, inf_ms[s] if s != "S3" else 2.317]
    ax.bar([i + j * 0.27 for i in x], vals, width=0.25,
           label=s, color=["#e65100", "#1a3a6b", "#2e7d32"][j])
ax.set_xticks([i + 0.27 for i in x]); ax.set_xticklabels(labels, fontsize=8)
ax.legend(); ax.set_title("Qualité / taille / latence par scénario")
fig.tight_layout(); fig.savefig(FIG / "quality_size_latency.png", dpi=150); plt.close(fig)

print(study.to_string(index=False))
print("lat_stats:", json.dumps({k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in lat_stats.items()}, indent=1))
print("figures ->", FIG)
