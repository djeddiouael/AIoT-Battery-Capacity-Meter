# Rapport de responsabilités — WP4 Sécurité, WP6 IA, contribution WP7

Équipe 09 — Battery Capacity Meter. Date : 23/12/2026.
Périmètre strict : WP4 (sécurité MQTT), WP6 (IA), et uniquement la
contribution évaluation WP7 liée à l'inférence IA Edge/Fog/Cloud.
WP1/WP2/WP3/WP5 non touchés. Aucun rebuild : audit puis correction
uniquement des éléments manquants/défectueux.

Légendes : `[M]` mesuré expérimentalement · `[I]` simulation/émulation ·
`[E]` estimé.

---

## WP4 — Sécurité MQTT : **VERIFIED LIVE**

### Ce qui existait déjà
- `fog/mosquitto/config/mosquitto.conf` : `allow_anonymous false`,
  `password_file`, `acl_file`, listener 8883 commenté.
- `fog/mosquitto/config/acl` : matrice edge09/fog09/dashboard09.
- `scripts/setup/setup_security.{sh,ps1}` : génération passwd + certificats.
- `.gitignore` : `passwd` et `certs/` exclus.

### Ce qui a été fait dans cette passe
1. **Exécution réelle du setup** (jamais exécuté avant) :
   - `passwd` généré via `mosquitto_passwd` dans Docker → hachage
     PBKDF2-SHA512 (`$7$`).
   - Certificats CA + serveur X.509 générés (365 j).
   - Listener TLS 8883 décommenté dans `mosquitto.conf`.
   - `docker-compose.yml` : port hôte `18883→8883` (8883 exclu/occupé
     sur cet hôte Windows — `netsh excludedportrange`).
2. **Corrections de bugs dans `setup_security.sh`** :
   - chemin `../fog` → `../../fog` ;
   - `touch passwd` → `rm -f` (`mosquitto_passwd -c` échoue sur fichier
     vide existant) ;
   - `MSYS_NO_PATHCONV=1` + `cygpath -w` pour OpenSSL sous Git Bash.
3. **Batterie de tests live créée** :
   `scripts/wp4/test_mqtt_security_live.py` — 23 assertions contre
   Mosquitto 2.1.4 réel en conteneur.

### Résultats — 23/23 PASS `[M]`
- Auth : anonyme, mauvais MDP, utilisateur inconnu → refusés ;
  credentials valides → acceptés (ports 1883 **et** TLS).
- ACL : publish autorisé/refusé jugé sur **livraison réelle** ;
  subscribe filtrée par ACL `read` (sémantique Mosquitto documentée :
  SUBACK peut être accordé sur `write`, la livraison est filtrée).
- TLS : bonne CA acceptée, mauvaise CA rejetée
  (`SSLCertVerificationError`), plaintext refusé sur port TLS,
  credentials invalides rejetés en TLS.

Preuves : `ai/results/wp4_security_live.txt`,
`docs/wp4/SECURITY_IMPLEMENTATION.md`,
`docs/wp4/SECURITY_TEST_REPORT.md`.

### Limites WP4
- `require_certificate false` → pas de mTLS (auth par login/MDP).
- Listener 1883 en clair actif (LAN labo).
- Test depuis ESP32 physique : **BLOCKED** (pas de matériel).
- Mots de passe par défaut dans le code = valeurs de dev
  (surchargeables par variables d'environnement).

---

## WP6 — Intelligence Artificielle : **ALREADY IMPLEMENTED AND VERIFIED**

Audit complet exécuté dans `docs/audit/FINAL_LIVE_VERIFICATION.md`
(section P2). Résumé des statuts :

| Sous-tâche | Statut | Preuve |
|---|---|---|
| A. Dataset (1600 éch. / 800 cellules) | ALREADY IMPLEMENTED AND VERIFIED | `ai/tests/test_dataset.py` — 0 NaN, 0 doublon, split par cellule sans fuite ; **100 % simulé**, documenté honnêtement |
| A. Séparation train/val/test | ALREADY IMPLEMENTED AND VERIFIED | aucun `cell_id` partagé entre splits (vérifié programmatiquement) |
| B. Modèles baseline + avancé | ALREADY IMPLEMENTED AND VERIFIED | Linear/RF/MLP rechargés, prédictions recalculées : MLP MAE=7,664, R²=0,584 — identique au rapport WP6 |
| B. Classification | ALREADY IMPLEMENTED AND VERIFIED | accuracy 0,771 ; faiblesse "morte" (3/14) reproduite et documentée |
| C. Quantification INT8 | ALREADY IMPLEMENTED AND VERIFIED (clarifié) | **weight-only** : poids stockés int8, calcul float32 — PAS de l'arithmétique INT8. MAE dégradation +0,012 ; taille −72 % `[M]` |
| D. Déploiement Edge | ALREADY IMPLEMENTED AND VERIFIED `[I-sim]` | headers C99 + test_data.h ; Wokwi : 200/200, MAE C↔Python=0,00025 (équivalence numérique, PAS la précision SoH), 2,3 ms `[I]` |
| D. Déploiement Fog | ALREADY IMPLEMENTED AND VERIFIED | `model_fog.joblib` = même hash que cloud ; inférence live OK |
| D. Déploiement Cloud | ALREADY IMPLEMENTED AND VERIFIED | `cloud_ml` confirmé en live ; **bug MODELS_DIR corrigé** (heuristique silencieuse → vrai MLP) |
| D. Fallback | ALREADY IMPLEMENTED AND VERIFIED | heuristique `cloud_heuristique_sans_modele` + 422 sur entrée invalide |
| E. Livrables WP6 | ALREADY IMPLEMENTED AND VERIFIED | `docs/wp6/*` (12 docs), `ai/models/{baseline,advanced,quantized}`, rapports PDF |

### Corrections WP6 dans cette passe
- `cloud/app.py` : `MODELS_DIR` relatif au fichier (défaut réel :
  lancé hors `cloud/`, le Cloud répondait en heuristique).
- Clarifications INT8 documentées (weight-only, pas INT8 arithmetic).

### Limites WP6
- Dataset 100 % synthétique — pas de mesures réelles de batterie.
- Détection des cellules "mortes" faible (rappel ~0,21) — limite
  inhérente aux données simulées, documentée.
- Edge = Wokwi `[I]`, pas ESP32 physique.

---

## WP7 — Contribution évaluation IA uniquement : **VERIFIED LIVE `[M]`**

Uniquement les activités liées à l'inférence IA Edge/Fog/Cloud.
Le reste de WP7 (protocole, robustesse réseau, rapport) appartient à
l'équipe — préservé tel quel.

### Mesures `[M]` (PC Windows + amqtt + services Python — PAS de l'ESP32)

| Scénario | Latence E2E | σ | n | Modèle utilisé |
|---|---|---|---|---|
| S1 Cloud→Edge | 41,2 ms | 7,3 | 15/15 | `cloud_ml` (vérifié live) |
| S2 Fog | 21,3 ms | 28,3 | 15/15 | `model_fog.joblib` |
| S3 Edge (Wokwi) | 5,6 ms | 2,0 | 15/15 | int8 C `[I-sim]` pour l'inférence |

- Robustesse : 5/5 messages récupérés après kill/redémarrage broker, ~30 s `[M]`.
- Protocole : `scripts/wp7/run_bench.py` (bugs SUBACK/warmup corrigés),
  `analyze_results.py`, `make_figures_extra.py`.
- Provenance : `ai/results/wp7/verified_model_fix/` = référence ;
  `pre_model_fix/`, `run2_*`, `run3_*`, `*_polling.csv` conservés et
  labellisés.
- Comparaison scénario dans `docs/wp6/SCENARIO_COMPARISON.md` +
  `docs/wp7/COMPARATIVE_STUDY.md` avec labels [M]/[I]/[E].

### Clarifications exigées — respectées
- Latences = PC+amqtt `[M logiciel]` ; composante S3 Wokwi `[I-sim]` ;
  jamais présentées comme de l'ESP32 physique.
- MAE=0,00025 C↔Python = équivalence numérique int8, **pas** la précision
  SoH (~7,7 pts MAE reste la vraie métrique).
- S3 = puback MQTT `[M-PC]` + inférence Wokwi `[I]`.

---

## Fichiers créés/modifiés (cette passe WP4-WP6-WP7)

| Fichier | Action |
|---|---|
| `fog/mosquitto/config/mosquitto.conf` | listener 8883 activé |
| `fog/mosquitto/config/passwd` | **créé** (gitignoré, PBKDF2) |
| `fog/mosquitto/config/certs/*` | **créés** (gitignorés) |
| `fog/docker-compose.yml` | port `18883:8883` |
| `scripts/setup/setup_security.sh` | 3 bugfix (chemin, rm -f, MSYS/cygpath) |
| `scripts/wp4/test_mqtt_security_live.py` | **créé** (23 tests) |
| `docs/wp4/SECURITY_IMPLEMENTATION.md` | **créé** |
| `docs/wp4/SECURITY_TEST_REPORT.md` | **créé** |
| `docs/wp4/README.md` | mis à jour |
| `docs/audit/FINAL_LIVE_VERIFICATION.md` | statut sécurité → VERIFIED LIVE |
| `ai/results/wp4_security_live.txt` | **créé** (preuve brute) |

(WP6/WP7 : modifications déjà listées dans `FINAL_LIVE_VERIFICATION.md` §P2.6.)

## Commandes de reproduction

```bash
bash scripts/setup/setup_security.sh          # passwd + certificats
cd fog && docker compose up -d mosquitto     # broker réel
cd .. && python scripts/wp4/test_mqtt_security_live.py   # 23/23
python -m pytest ai/tests tests -q           # 30 passed, 1 skipped (sans broker amqtt)
```

## Statuts finaux

- WP4 Sécurité : **VERIFIED LIVE** (sauf mTLS/ESP32 physique : BLOCKED)
- WP6 IA : **ALREADY IMPLEMENTED AND VERIFIED**
- WP7 contribution IA : **VERIFIED LIVE `[M]`**
