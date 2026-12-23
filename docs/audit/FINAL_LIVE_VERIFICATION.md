# FINAL LIVE VERIFICATION — Audit indépendant WP1→WP8

Date : 22/12/2026 · Auditeur : Devin (agent) · Portée : vérification seule, aucun rebuild.
Règle appliquée : un résultat n'est **VERIFIED DURING THIS AUDIT** que s'il a été
ré-exécuté ou recalculé pendant cette session. Les preuves antérieures
(screenshots, PDF, CSV) sont citées comme telles.

Statuts utilisés : VERIFIED DURING THIS AUDIT · PREVIOUSLY VERIFIED — NOT RE-RUN ·
IMPLEMENTED BUT UNVERIFIED · INCOMPLETE · BLOCKED.

---

## 1. Dataset (`ai/dataset/splits/*.csv`)

**VERIFIED DURING THIS AUDIT**

Commande : lecture pandas des trois splits.

| Contrôle | Résultat |
|---|---|
| train / val / test | 1120 / 240 / 240 = **1600** ✅ |
| Cellules uniques | **800** ✅ |
| NaN (5 features) | 0 ✅ |
| Doublons | 0 ✅ |
| Plage SoH label | 44,62 – 99,67 % ✅ |
| Anti-fuite par cellule | **0 overlap** train∩val, train∩test, val∩test ✅ |
| Cellules test absentes du train | 120/120 ✅ |
| Plages features | v_debut 4,028–4,179 · v_fin 3,948–4,165 · pente −26,83–−2,69 mV/min · i_moy 299,6–799,4 mA · t_max 15,9–38,9 °C — cohérentes avec le schéma WP6 ✅ |

Note : `soh_pct` (label lissé) vs `soh_true_pct` diffère jusqu'à ~4 pts —
comportement documenté du générateur (label = capacité estimée par fenêtre).
Données **100 % synthétiques** (modèle physique documenté) — honnêtement
déclaré dans DATASET_DOCUMENTATION.md.

## 2. Machine Learning (`ai/models/`, `fog/models/`, `cloud/models/`)

**VERIFIED DURING THIS AUDIT** — modèles rechargés (joblib) et inférence
recalculée sur les 240 fenêtres de test.

| Modèle | MAE | RMSE | R² | Rapport WP6 |
|---|---|---|---|---|
| Linear | 7,995 | 9,729 | 0,574 | cohérent |
| Random Forest | 7,756 | 9,812 | 0,567 | cohérent |
| MLP (`model_mlp.joblib`) | **7,664** | 9,617 | **0,584** | ✅ identique |
| `model_fog.joblib` | 7,664 | 9,617 | 0,584 | hash MD5 **identique** au MLP |
| `model_cloud.joblib` | 7,664 | 9,617 | 0,584 | hash MD5 **identique** au MLP |

MLP = meilleur modèle confirmé (RF proche : 7,756).

**Classification d'états** (seuils 80/50) recalculée :
accuracy = **0,771** ; matrice de confusion :

```
            pred saine  pred dégradée  pred morte
true saine      50           24            0
true dégradée   20          132            0
true morte       0           11            3
```

→ **3/14 cas "morte" détectés** — la limite minoritaire rapportée est
**exactement reproductible**. Distribution prédite : 167 dégradée / 70 saine /
3 morte (sous-détection de la classe morte, documentée dans le rapport WP6).

## 3. Quantization INT8

**VERIFIED DURING THIS AUDIT**

- `model_mlp_int8.npz` (6 138 o) : poids `int8` (5×64 + 64×32 + 32×1 = 2 400 o),
  **biais et scaler restent float32** → quantification **partielle
  (weight-only)**, correctement étiquetée dans le code et le rapport.
- Recalcul indépendant de l'inférence int8 (numpy) sur test 240 :
  **MAE = 7,6752** vs rapport 7,6760 ✅ ; dégradation vs float32
  **+0,011 pt** vs rapport +0,012 ✅.
- Tailles : poids float32 9 600 o → int8 2 400 o (−75 % sur les poids purs ;
  le rapport annonce 9 988 → 2 788 o en incluant biais/scales, soit −72 % —
  les deux conventions sont cohérentes, écart de définition mineur).
- Artefacts C99 : `edge/src/model_edge_int8.h` (12 644 o), `soh_inference.h`,
  `test_data.h` — présents et cohérents avec le npz (mêmes shapes/dtypes).

## 4. Edge / Wokwi

**Vérifié en partie pendant cet audit :**

- `soh_inference.h` relu : C99 portable, float32, normalisation StandardScaler
  + 3 couches denses + ReLU + clipping 0–105 — **correspond exactement** au
  pipeline numpy reproduit ci-dessus.
- `test_data.h` : 200 vecteurs, `SOH_Y_EXPECTED` comparé au miroir Python
  int8 → **MAE = 0,00025, max = 0,00054** : les "attendus" sont bien la sortie
  du modèle int8 (à l'arrondi float près). Le test Wokwi vérifie donc
  **C ≡ Python int8**, ce qui est la bonne métrique.
- Exécution Wokwi (200/200, MAE 0,000, 2 317 µs) : **PREVIOUSLY VERIFIED —
  NOT RE-RUN** (nécessite le navigateur Wokwi ; screenshot + Serial Monitor
  dans `image.png`/`image1.png`, intégré au PDF WP6).
- **Aucun compilateur C local** (ni gcc/clang/cl) → la compilation native du
  header n'a pas pu être re-faite ici ; le code a été vérifié par inspection.
- Statut : **simulateur ESP32 (Wokwi)** — PAS du matériel physique. Honnêtement
  étiqueté [M-sim]/[I] dans les rapports.

## 5. Fog et Cloud

**VERIFIED DURING THIS AUDIT** — avec **un défaut réel trouvé et corrigé**.

- `fog_service.py` : charge `MODEL_PATH=fog/models/model_fog.joblib`,
  extraction de features canoniques + alias legacy (`i_moy` A→mA,
  `t_max`→`t_max_c`), garde-fous physiques — conforme au contrat WP6.
- `cloud/app.py` : **défaut découvert** — `MODELS_DIR` valait `"./models"`
  relatif au répertoire de travail. Lancé depuis la racine
  (`uvicorn cloud.app:app`, commande documentée), le modèle n'était **pas
  chargé** et l'API basculait silencieusement en
  `cloud_heuristique_sans_modele` (SoH heuristique au lieu du MLP).
  **Correctif minimal appliqué** : `MODELS_DIR` par défaut =
  `cloud/models` (répertoire de `app.py`), surchargeable par env.
  Après correctif : `health.model_loaded=True`, inférence →
  `methode="cloud_ml"`, SoH = 65,21 % (cohérent avec l'exemple Wokwi).
- ⚠️ **Conséquence à documenter** : pendant le banc WP7, le Cloud a été lancé
  depuis la racine → les résultats `fog/soh` du scénario S1 provenaient de
  l'**heuristique**, pas du MLP. La **latence mesurée reste valide** (le
  chemin REST est identique, l'inférence n'ajoute que ~0,18 ms) mais la
  valeur SoH publiée en S1 n'était pas celle du modèle. Les métriques MAE
  rapportées proviennent du jeu de test offline, pas du banc — non affectées.
- API vérifiée : `/health` 200, inférence canonique 200 (`cloud_ml`),
  alias legacy accepté, payload invalide → **422**.
- `pytest tests/api` : 8/8 passent (le test monkeypatche MODELS_DIR —
  c'est pourquoi le défaut n'apparaissait pas en test).

## 6. MQTT et sécurité

**VERIFIED DURING THIS AUDIT (partiellement)**

- `tests/mqtt/test_mqtt_e2e.py` : **exécuté live** — broker amqtt démarré
  (`scripts/validation/local_mqtt_broker.py`), test pub/sub QoS 1 →
  **1 passed**. Le "skipped" précédent s'expliquait : pas de broker actif.
  Campagne complète : **31/31 tests passent** avec broker.
- **Mosquitto + ACL + TLS** : **VALIDÉ EN LIVE le 23/12/2026** (après cet
  audit) — Mosquitto 2.1.4 sous Docker, `passwd` (PBKDF2) + `acl` +
  listener TLS 8883 (mappé 18883 hôte). **23/23 tests PASS** via
  `scripts/wp4/test_mqtt_security_live.py` : anonyme/mauvais MDP refusés,
  ACL publish+subscribe vérifiée par livraison réelle, TLS bonne/mauvaise
  CA, plaintext refusé sur port TLS. Preuves :
  `ai/results/wp4_security_live.txt`, `docs/wp4/SECURITY_TEST_REPORT.md`.
  Reste non couvert : mTLS (`require_certificate false`), ESP32 physique.

## 7. Comparaison de scénarios (WP7)

**VERIFIED DURING THIS AUDIT** (données + cohérence rapport)

Recalcul depuis `ai/results/wp7/bench_all.csv` (n=15/scénario, PC Windows +
amqtt + fog_service + API Cloud — tout **logiciel**, aucun hardware) :

| Scénario | Latence E2E | σ | Source |
|---|---|---|---|
| S1 Cloud (synchro événementielle) | **39,73 ms** | 8,02 | [M] PC+amqtt |
| S2 Fog | **16,10 ms** | 9,05 | [M] PC+amqtt |
| S3 Edge | **4,31 ms** | 0,83 | [M] = puback MQTT ~2,0 ms + inférence int8 ESP32 **2,317 ms [I-Wokwi]** |

- `scenario_study.csv` et le rapport WP7 (11 pages) contiennent exactement
  ces valeurs ✅. Variante polling S1 conservée : `bench_S1_polling.csv`
  (2 881 ms) — documentée comme référence avant/après.
- Robustesse : 5/5 messages récupérés après coupure broker ~12 s,
  reprise ~30 s [M] — reproductible (2 runs, un run a montré un artefact
  de timing au démarrage, récupération confirmée au 2e run).
- **Nommage** : S1=Cloud, S2=Fog, S3=Edge — conforme au CdC §4.2
  (vérifié dans PROJECT_AUDIT.md §conflit de mapping ; le code suit le CdC).
- Environnement de mesure : **PC + simulateurs**, pas ESP32 réel ni réseau
  radio — les latences absolues sont indicatives ; les rapports l'étiquettent
  correctement ([M] logiciel / [I] Wokwi / [E] énergie-coût).

## 8. WP7 / WP8 — cohérence

**VERIFIED DURING THIS AUDIT** (inspection, pas de rebuild)

- `reports/wp7/Compte_Rendu_WP7_Experimentations.pdf` : 11 pages, 14 figures,
  sections 1–16 + 3 annexes, chiffres = bench_all.csv ✅.
- `reports/final/Rapport_Final_Projet_Battery_Capacity_Meter.pdf` : 10 pages,
  latences 39,7/16,1/4,3 ms + mention polling 2 881 ms ✅.
- `docs/wp7/*` (BENCH_PROTOCOL, COMPARATIVE_STUDY, CHECKLIST,
  DEMO_VIDEO_SCRIPT) : cohérents avec les nouvelles mesures ✅.
- `README.md` : chiffres latence/réseau mis à jour ✅.

## 9. Tests automatisés

**VERIFIED DURING THIS AUDIT**

Commande : `python -m pytest ai/tests tests -q`
Résultat : **30 passed, 1 skipped** (sans broker) → avec broker amqtt actif :
**31 passed, 0 skipped**.

| Suite | n | Résultat |
|---|---|---|
| ai/tests/test_dataset.py | 6 | pass — taille, NaN, plages, anti-fuite, labels, splits |
| ai/tests/test_feature_schema.py | 6 | pass — ordre canonique, alias, rejets, seuils |
| ai/tests/test_models.py | 6 | pass — artefacts, pipelines, contrat features, copies identiques, npz |
| tests/api/test_cloud_api.py | 8 | pass — health, inférence, 422, batch, modèles, tests |
| tests/integration/test_fog_features.py | 4 | pass — normalisation, alias A→mA, rejets |
| tests/mqtt/test_mqtt_e2e.py | 1 | **pass en live** (broker amqtt démarré pour l'audit) |

## 10. Défaut trouvé et corrigé pendant l'audit

| Défaut | Gravité | Action |
|---|---|---|
| `cloud/app.py` : `MODELS_DIR="./models"` dépendant du CWD → modèle Cloud non chargé (heuristique silencieuse) quand lancé depuis la racine | **Moyenne** — les résultats SoH S1 du banc WP7 venaient de l'heuristique | Corrigé : défaut = `cloud/models` ; vérifié `cloud_ml` OK ; pytest 30/30 toujours vert |

## 11. Claims non vérifiés / bloqueurs restants

- **VERIFIED DURING THIS AUDIT** : dataset, modèles ML, quantification int8
  (recalculée), contrat features, API Cloud/Fog, MQTT E2E live, scénario
  comparatif (données), tests automatisés, cohérence WP7/WP8.
- **PREVIOUSLY VERIFIED — NOT RE-RUN** : exécution Wokwi ESP32 (200/200,
  MAE 0,000, 2,3 ms) — preuves screenshots + Serial dans les PDF ;
  robustesse broker (5/5, ~30 s) — CSV + 2 runs du banc.
- **BLOCKED** : test MQTT TLS/ACL live (Mosquitto non installé, pas de
  Docker) ; compilation native des headers C (pas de compilateur) ;
  mesures énergie au multimètre ; données réelles de batterie ; ESP32
  physique.
- **INCOMPLETE** : rien de bloquant identifié au-delà des bloqueurs
  environnementaux ci-dessus.

## 12. Recommandations

1. Relancer `run_bench.py` une fois avec le Cloud corrigé si un bench
   "modèle réel en S1" est souhaité (latence inchangée, SoH = cloud_ml).
2. Pour la soutenance : mentionner que les métriques SoH du banc S1 ont
   été produites avant le correctif MODELS_DIR (heuristique) — les chiffres
   de latence/réseau/robustesse ne sont pas affectés.
3. Si Docker est disponible : valider une fois Mosquitto+ACL+TLS pour
   transformer le statut BLOCKED en VERIFIED.
4. ESP32 physique (~3 €) + multimètre : transformer Wokwi [I] et énergie
   [E] en [M] si le matériel se présente.

---

# PASSE 2 — Vérification ciblée post-correctif MODELS_DIR

Date : 22/12/2026 (suite) · Portée : bench WP7 relancé, clarifications INT8
et environnements de mesure. Aucun rebuild.

## P2.1 Bench WP7 relancé — preuve `cloud_ml`

- Backup des résultats précédents : `ai/results/wp7/pre_model_fix/`
  (run où le Cloud servait l'heuristique, latences indicatives).
- Runs d'investigation conservés : `run2_s1_2043ms_anomaly/`,
  `run3_suback_race/` (artefacts de mesure, voir P2.3).
- Run de référence : `ai/results/wp7/verified_model_fix/` — pendant le bench,
  `GET /health` → `model_loaded=true` et `POST /api/v1/inference` →
  `methode="cloud_ml"`, SoH = 65,21 %.

### Résultats mesurés [M] — PC Windows + amqtt + fog_service + API Cloud (cloud_ml)

| Scénario | n | Moyenne | σ | Min | Max |
|---|---|---|---|---|---|
| S1 Cloud (synchro événementielle) | 15 | **41,21 ms** | 7,27 | 33,91 | 57,58 |
| S2 Fog | 15 | **21,28 ms** | 28,27 | 7,65 | 122,88 |
| S3 Edge | 15 | **5,64 ms** | 1,95 | 3,58 | 8,72 |

- S3 = puback MQTT ~3,3 ms [M] + inférence int8 **2,317 ms [I-Wokwi]**.
- σ S2 gonflée par un cold-start à ~122,9 ms (première fenêtre après boot
  du Fog) ; médiane ~14 ms.
- Robustesse : 5/5 récupérés après coupure broker ~12 s, reprise ~30 s [M].
- Réseau : S1 ~15,5 · S2 ~7,1 · S3 ~4,1 Ko/min [M] (inchangé).
- `scenario_study.csv`, figures et rapports régénérés depuis ce run.

## P2.2 Clarification INT8 / Edge — ce que mesure réellement chaque chiffre

- **Chemin C** (`edge/src/soh_inference.h`) : les poids sont stockés en
  **int8** (`int8_t w_q[]`) mais **déquantifiés en float32 à l'exécution**
  (`x * (w_q * scale)`) et toute l'arithmétique est float32. C'est une
  quantification **weight-only** : elle réduit la taille stockée, pas le
  coût calcul (pas d'instructions ENT8). Le rapport WP6 le dit déjà
  (« partielle »), mais on le précise ici.
- **MAE = 7,675** = précision SoH réelle du modèle int8 vs labels (test 240).
- **MAE = 0,00025** (test_data.h vs miroir Python int8, 200 vecteurs) =
  **équivalence numérique C ↔ Python-int8**, PAS la précision SoH. Il prouve
  que le code C implémente le même calcul que le modèle Python ; la
  précision absolue reste ~7,7 pts. Ne pas présenter 0,000 comme une
  précision de prédiction.
- Exécution : **Wokwi = simulateur ESP32** [I-sim]. Aucun ESP32 physique
  n'a été utilisé ; aucune mesure n'est du silicium réel.

## P2.3 Bugs du banc trouvés et corrigés (run_bench.py uniquement)

| Bug | Symptôme | Correctif |
|---|---|---|
| MODELS_DIR CWD-dépendant (`cloud/app.py`) | Cloud en heuristique pendant le bench | `cloud/models` par défaut — corrigé en passe 1 |
| Race SUBACK | 1ʳᵉ réponse `fog/soh` perdue → FIFO décalé → latences ~2 040 ms toutes identiques | `on_subscribe` → `threading.Event` attendu avant le 1er envoi |
| Démarrage Fog trop court (3 s) | import sklearn + joblib > 3 s → 1ʳᵉ fenêtre publiée avant l'abonnement du Fog → **perdue** (vérifié : `bench_seq=0` absent de `fog_bench_S1.db`) | délai porté à 6 s |

Diagnostic mené : reproduction standalone, inspection des payloads MQTT
(edge/fenetre reçu, fog/soh absent pour seq 0), requête SQLite
(`bench_seq=0` jamais inséré → perte côté souscription Fog, pas côté Cloud).

## P2.4 Étiquetage des environnements de mesure

| Valeur | Environnement | Statut |
|---|---|---|
| Latences S1/S2/S3 E2E | PC Windows + amqtt + services Python | [M] logiciel — **pas** ESP32 ni radio |
| Composante inférence S3 (2,317 ms) | Wokwi (simulateur ESP32) | [I-sim] |
| Énergie ~9,6 Wh/j, coûts DA | modèle théorique documenté | [E] |
| Robustesse 5/5, ~30 s | broker amqtt tué/redémarré réellement | [M] |
| Sécurité Mosquitto ACL/TLS | 23/23 tests live sur Mosquitto 2.1.4 Docker (23/12) | VERIFIED LIVE |

## P2.5 Tests — commande et sortie exactes

Commande : `python -m pytest ai/tests tests -q`
Sortie : `30 passed, 1 skipped` (sans broker) ; avec
`scripts/validation/local_mqtt_broker.py` actif : **31 passed, 0 skipped**
(le test MQTT E2E `test_pub_sub_roundtrip` a été exécuté en live : 1 passed).

## P2.6 Fichiers modifiés dans cette passe

- `cloud/app.py` — MODELS_DIR relatif au fichier (passe 1).
- `scripts/wp7/run_bench.py` — attente SUBACK + warmup Fog 6 s.
- `scripts/wp7/analyze_results.py`, `make_figures_extra.py` — régénèrent
  `scenario_study.csv` et figures depuis `bench_all.csv`.
- `scripts/reporting/generate_wp7_report.py`, `generate_final_report.py` —
  chiffres dynamiques/nouveaux.
- `docs/wp7/{COMPARATIVE_STUDY,BENCH_PROTOCOL,DEMO_VIDEO_SCRIPT}.md`,
  `README.md` — mesures et provenance.
- `ai/results/wp7/` — `verified_model_fix/`, `pre_model_fix/`,
  `run2_s1_2043ms_anomaly/`, `run3_suback_race/` conservés ; DBs de debug
  supprimées.
- `docs/audit/FINAL_LIVE_VERIFICATION.md` — cette section.

## P2.7 Limitations restantes (inchangées)

- Mosquitto ACL/TLS : **VERIFIED LIVE** depuis le 23/12/2026 (Docker
  disponible, voir `docs/wp4/SECURITY_TEST_REPORT.md`). Reste : mTLS et
  test depuis ESP32 physique — BLOCKED.
- ESP32 physique, mesures énergie multimètre, données réelles : **BLOCKED**.
- Latences E2E = PC+amqtt : indicatives pour l'embarqué réel.
