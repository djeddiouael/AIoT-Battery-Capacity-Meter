# WP7 — Liste de contrôle (cahier des charges §4.2 / E7)

- [x] Banc de mesure : latence E2E (moyenne + σ, 15 répétitions/scénario) — `run_bench.py`
- [x] Volume réseau mesuré (octets/min par topic) — `net_bytes_*`
- [x] Robustesse : coupure broker 12 s → 5/5 messages récupérés — `bench_robustness.csv`
- [x] Qualité modèle : MAE test 240 fenêtres, identique S1/S2/S3 — `wp6_metrics.json`
- [x] Ressources : taille modèle, latence inférence PC + ESP32 Wokwi
- [x] Énergie : estimation documentée [E] (P=0,4 W, duty cycle expliqué)
- [x] Coût : estimation [E] documentée
- [x] Tableau chiffré + graphiques + discussion — `scenario_study.csv`, `figures/`
- [x] Recommandation de placement justifiée par les mesures — hybride S2+S3+S1
- [x] Encadré « Limites de la simulation » (Annexe F.8) — `COMPARATIVE_STUDY.md` §4
- [x] Rapport WP7 — `reports/wp7/Compte_Rendu_WP7_Experimentations.pdf`
- [x] Code reproductible — `scripts/wp7/run_bench.py`, `analyze_results.py`
- [x] ZIP de dépôt — `AIoT_Battery_Capacity_Meter_Equipe09.zip`
- [ ] Vidéo de démonstration 3–5 min — `DEMO_VIDEO_SCRIPT.md` (enregistrement équipe)
- [ ] Mesures sur matériel ESP32 réel (optionnel, Wokwi en substitut documenté)
