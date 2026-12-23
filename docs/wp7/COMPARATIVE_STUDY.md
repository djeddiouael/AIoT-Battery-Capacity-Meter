# WP7 — Étude comparative S1 / S2 / S3

Données : `ai/results/wp7/scenario_study.csv` · Protocole : `BENCH_PROTOCOL.md`
Étiquettes : **[M]** mesuré · **[I]** indicatif simulateur · **[E]** estimé.

## 1. Résultats mesurés

### Latence de bout en bout ( mesure → décision SoH )

| Scénario | n | Moyenne | σ | Min | Max | Label |
|---|---|---|---|---|---|---|
| S3 Edge | 15 | **5,64 ms** | 1,95 | 3,58 | 8,72 | [M] (≈3,3 ms puback MQTT + 2,317 ms inférence Wokwi) |
| S2 Fog | 15 | **21,28 ms** | 28,27 | 7,65 | 122,88 | [M] (σ gonflée par un cold-start ~123 ms) |
| S1 Cloud (événementiel, `cloud_ml`) | 15 | **41,21 ms** | 7,27 | 33,91 | 57,58 | [M] |
| S1 Cloud (polling 5 s, avant) | 15 | 2 881 ms | 1 451 | 815 | 4 988 | [M] |

**Provenance de ce run** (`verified_model_fix/`) : exécuté après le correctif
`MODELS_DIR` — `/health` a confirmé `model_loaded=true` et l'inférence
`methode="cloud_ml"` (SoH = 65,21 %) **pendant** le banc. Le run précédent
(`pre_model_fix/`) utilisant l'heuristique Cloud est conservé pour
comparaison ; ses latences restent indicatives (chemin REST identique).

Depuis l'optimisation WP7, la boucle de synchronisation Fog→Cloud est
**événementielle** (`threading.Event` réveillé à chaque fenêtre, polling 5 s
conservé en filet de sécurité) : la latence S1 est passée de ~2,9 s à
**~41 ms** (×~70). Le mode polling reste mesurable via `SYNC_INTERVAL_S`
et les données `bench_S1_polling.csv` sont conservées comme référence.

Corrections du banc appliquées entre les runs : attente du SUBACK avant le
premier envoi (`on_subscribe` → `threading.Event`) et délai de démarrage Fog
porté à 6 s (import sklearn + chargement joblib). Sans elles, la première
fenêtre pouvait être publiée avant que le Fog ne soit abonné
(perte silencieuse → apparente latence ~2 s par décalage FIFO).

### Qualité du modèle (jeu de test 240 fenêtres, cellules jamais vues)

| Scénario | Modèle | MAE (pts SoH) | Label |
|---|---|---|---|
| S1, S2 | MLP float32 (Pipeline sklearn) | 7,664 | [M] |
| S3 | MLP int8 (edge) | 7,676 | [M] |

Qualité identique sur les trois scénarios : le même modèle est déployé,
seul le point d'inférence change.

### Ressources embarquées

| Scénario | Taille modèle | Inférence | Label |
|---|---|---|---|
| S1/S2 | 80 378 o (joblib) | 0,177 ms PC | [M] |
| S3 | ~3 300 o int8 | 0,017 ms miroir / **2,317 ms ESP32 (Wokwi)** | [M] |

### Réseau

| Scénario | Trafic MQTT+REST | Label |
|---|---|---|
| S1 | ~15,5 Ko/min (edge→fog + fog→cloud) | [M] |
| S2 | ~7,1 Ko/min | [M] |
| S3 | ~4,1 Ko/min (+ `edge/soh` ~100 o/fenêtre) | [M] |

### Énergie (nœud Edge, estimation documentée) [E]

Modèle : ESP32 actif Wi-Fi ≈ 0,4 W ; l'inférence int8 (2,3 ms / fenêtre 180 s)
a un duty cycle de 1,3×10⁻⁵ — **négligeable**. Consommation edge quasi
identique entre scénarios (~9,6 Wh/j) car la télémétrie est la même ;
la différence est côté infrastructure (Fog/Cloud sur secteur).

### Robustesse

| Test | Résultat | Label |
|---|---|---|
| Coupure broker 12 s, 5 fenêtres publiées | **5/5 récupérées** après restart | [M] |
| Temps de reprise (restart + reconnect fog) | ~30 s | [M] |
| S1 hors-ligne Cloud | aucune (buffer Fog seul) | [M] archi |
| S2 hors-ligne Cloud | buffer SQLite `synced` complet | [M] archi |
| S3 hors-ligne total | inférence locale maintenue | [M] archi |

### Coût [E]

Ordre de grandeur : S1 = abonnement Cloud (0 DA en offre gratuite,
coût récurrent) ; S2 = 1 nœud Fog par site (~PC existant, 0 DA
supplémentaire) ; S3 = calcul sur l'ESP32 déjà déployé (0 DA).

## 2. Discussion

- **S1 (Cloud)** : en mode événementiel la latence est ~41 ms — viable même
  pour un contrôle quasi temps réel. En polling 5 s elle était ~2,9 s :
  le mode de synchro est un paramètre d'architecture. Reste dépendant du
  Cloud (coupe → buffer Fog seulement).
- **S2 (Fog)** est le meilleur compromis mesuré : latence ~21 ms (médiane
  ~14 ms, un cold-start à ~123 ms), robustesse hors-ligne Cloud (SQLite),
  même qualité de modèle, coût nul en l'état.
- **S3 (Edge)** est le plus rapide (~5,6 ms) et le plus robuste (fonctionne
  sans aucun réseau), mais limite le modèle à ~3 Ko int8 et complique les
  mises à jour OTA.
- La qualité SoH est identique partout → **le choix est architectural,
  pas algorithmique**.

## 3. Recommandation

**Placement hybride (recommandé par le CdC comme scenario hybride autorisé)** :
- **S3 Edge** pour la décision critique (alerte batterie, coupure 3,00 V)
- **S2 Fog** comme plan de contrôle principal (inférence, stockage, supervision locale)
- **S1 Cloud** pour la supervision globale, l'archivage et le ré-entraînement

Ce placement correspond à l'architecture déjà déployée : S2 par défaut,
S3 pour `edge/soh`, S1 pour la synchronisation Cloud.

## 4. Encadré — Limites de la simulation (Annexe F.8)

- Mesures effectuées sur PC + broker amqtt local : les latences absolues
  seront différentes sur ESP32 réel + réseau Wi-Fi/4G (latence radio
  typique +10–200 ms). Les **ordres de grandeur relatifs** S1≫S2≈S3 tiennent.
- L'énergie est un modèle [E] (0,4 W actif), pas une mesure au multimètre.
- En mode événementiel, les ordres de grandeur relatifs S1≈S2≈S3 tiennent
  (~41 / ~21 / ~6 ms) ; la variante polling 5 s (S1 ≈ 2,9 s) est conservée
  comme mesure de référence dans `bench_S1_polling.csv`.
- Aucune perte de message MQTT n'a été injectée (QoS 1 absorbe les
  déconnexions courtes) ; la perte prolongée reste couverte par le tampon
  SQLite Fog.
