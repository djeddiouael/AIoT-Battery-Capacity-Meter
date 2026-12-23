# WP6 — Étude comparative des scénarios S1 / S2 / S3

Même modèle (MLP 5-64-32-1), mêmes données, mêmes features.
Étiquettes : **[M]** mesuré · **[I]** indicatif simulateur/PC · **[E]** estimé.

## Tableau comparatif

| Métrique | S1 — Cloud | S2 — Fog | S3 — Edge |
|---|---|---|---|
| **Qualité modèle (MAE SoH)** | 7.66 [M] | 7.66 [M] | 7.68 int8 [M] |
| **Taille modèle** | 80 Ko joblib [M] | 80 Ko joblib [M] | ~3,3 Ko int8 [M] |
| **Latence inférence** | 0,18 ms PC + réseau [I] | 0,18 ms PC [M PC] | ~0,017 ms miroir / <1 ms ESP32 [E] |
| **Latence bout-en-bourne** | Edge→MQTT→Fog→HTTPS→Cloud→retour : dominant réseau WAN [E] | Edge→MQTT→Fog local : ~RTT LAN + 0,2 ms [E] |ocale : calcul seul <1 ms [E] |
| **Volume montant** | télémétrie 136 o×1 Hz ≈ 8,2 Ko/min + fenêtre 119 o [E] | idem Fog seulement (pas de HTTPS) [E] | télémétrie réduite + `edge/soh` 102 o une fois [E] |
| **RAM Edge requise** | file MQTT seule | file MQTT seule | + ~512 o buffer inférence [E] |
| **Flash Edge** | inchangé | inchangé | + ~3,3 Ko [E] |
| **Énergie Edge (est.)** | radio MQTT + attente réponse [E] | idem | + <1 µAh/test (MAC float) [E] |
| **Robustesse coupure Internet** | **aucune estimation** (dépend Cloud) [M archi] | **estimation conservée** si LAN/MQTT tient ; buffer SQLite `synced` [M archi] | **estimation conservée** même sans réseau [M archi] |
| **Robustesse coupure broker** | aucune | aucune (sauf tampon Edge à ajouter) | `edge/soh` retained/replay possible [E] |
| **Coût infrastructure** | VM/Cloud requis [E] | PC Fog local [E] | minimal [E] |
| **Mise à jour modèle** | GET `/api/v1/modeles/{v}` + redeploy [M] | idem via REST [M] | OTA/sketch (hors scope, CdC F.4) [E] |

## Mesures réelles obtenues [M]

- Inférence MLP pipeline (PC) : **0,177 ms**/échantillon (1000 reps).
- RF baseline : 26,8 ms (200 arbres — trop lent pour l'Edge, d'où le MLP).
- Miroir int8 (mêmes ops que le C) : **0,0167 ms**/échantillon numpy ;
  équivalent C float32 sur ESP32 estimé <1 ms [E].
- Payloads : télémétrie 136 o, fenêtre 119 o, résultat SoH 102 o.
- E2E MQTT+REST vérifié en live (voir FOG_CLOUD_INTEGRATION.md).

## Discussion

- **Qualité** : identique partout (±0,02 pt pour l'int8) — le placement ne
  dégrade pas le modèle.
- **Latence** : S3 ≪ S2 ≪ S1 ; l'écart S2/S1 dépend du RTT Fog↔Cloud.
- **Réseau/énergie** : S3 réduit le trafic montant (télémétrie allégée +
  un seul message résultat) ; S1 et S2 envoient tout au Fog.
- **Robustesse** : S3 > S2 > S1 — la hiérarchie Edge→Fog→Cloud du CdC est
  confirmée : plus l'inférence est proche de la donnée, plus le système
  survit aux pannes réseau.
- **Coût/flexibilité** : S1 centralise (facile supervision, modèle lourd
  possible) ; S2 équilibre (local + supervision) ; S3 autonome mais modèle
  figé dans le firmware.

## Recommandation

**S2 (Fog) comme placement principal**, S3 pour la décision critique
(coupure sécurité) et S1 pour la supervision/enrichissement — c'est
d'ailleurs l'architecture hybride déjà en place : le Fog infère localement
(S2), l'Edge peut inférer seul (S3), le Cloud garde la vue globale et le
ré-entraînement (S1). Cette répartition correspond au rôle de chaque
couche du CdC §4.1 et aux mesures ci-dessus.
