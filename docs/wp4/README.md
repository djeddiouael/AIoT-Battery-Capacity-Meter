# WP4 — Communication, broker et sécurité (22/11–20/12/2026)

- `Compte_Rendu_Jalon3_Equipe09_WP4_WP5_Final (2).pdf` — compte rendu
  officiel (preuves E5 : rejet anonyme, ACL, QoS 1).
- `environnement_jalon2/` — test Mosquitto local du Jalon 2 (archivé,
  remplacé par la pile sécurisée du Jalon 3).

Code : `fog/mosquitto/config/` (passwd+ACL+TLS), `fog/docker-compose.yml`,
`firmware/esp32/edge_mqtt_esp32.h` (client ESP-IDF QoS 1),
`scripts/setup/` (génération passwd + certificats),
`scripts/validation/simulate_edge_e2e.py`,
`scripts/wp4/test_mqtt_security_live.py` (batterie de tests live).

- `SECURITY_IMPLEMENTATION.md` — architecture, config, matrice ACL.
- `SECURITY_TEST_REPORT.md` — **23/23 tests PASS** contre Mosquitto 2.1.4
  réel sous Docker (auth, ACL, TLS 8883) — VERIFIED LIVE.

Statut : **validé** au Jalon 3 (20/12/2026) **et re-validé en live**
(23/12/2026) sur broker Mosquitto Dockerisé.
