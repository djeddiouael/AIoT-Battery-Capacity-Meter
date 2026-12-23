# Architecture Edge / Fog / Cloud — Équipe 09

Référence : CdC §4.1 + fiche WP1 + dossier Jalon 2 + implémentation WP4/WP5/WP6.

## Topologie

```
┌───────────────────────── ESP32 (Edge) ─────────────────────────┐
│  ADS1115 (V,I) + DS18B20 (T) → FreeRTOS 4 tâches → 1 Hz       │
│  fenêtre 180 s → 5 features → [S3] inférence int8 locale       │
│  MQTT QoS1 : edge/{telemetrie,etat,fenetre,soh}                │
└──────────────────────────┬────────────────────────────────────┘
                           │ MQTT (Mosquitto, auth+ACL, TLS 8883)
┌──────────────────────────▼────────────────── Fog ──────────────┐
│  mosquitto : m2i2a/equipe09/#                                 │
│  fog_service.py : SQLite WAL (tampon synced) + [S2] model_fog  │
│  Node-RED : dashboard (:1880/ui)                              │
└──────────────────────────┬────────────────────────────────────┘
                           │ HTTPS/REST (par lots de 50)
┌──────────────────────────▼────────────────── Cloud ────────────┐
│  FastAPI : /api/v1/{mesures,inference,modeles,tests}          │
│  SQLite cloud_battery.db + [S1] model_cloud.joblib             │
└───────────────────────────────────────────────────────────────┘
```

## Scénarios (numérotation CdC §4.2 — voir audit §5.4)

- **S1 = Cloud** : l'Edge envoie la fenêtre au Fog → Cloud infère →
  résultat relayé `fog/soh`. Robuste : non (dépend Internet).
- **S2 = Fog** : le Fog infère localement (`model_fog.joblib`) →
  `fog/soh`. Robuste : oui si LAN/MQTT tient.
- **S3 = Edge** : l'ESP32 infère (modèle int8) → `edge/soh`. Robuste :
  oui, autonome.

> La fiche WP1 utilisait initialement S1=Edge/S3=Cloud ; le dossier
> Jalon 2 documente le passage à la numérotation du CdC. Le code et la
> doc WP6 utilisent **S1=Cloud, S2=Fog, S3=Edge** partout.

## Contrats

- MQTT : `docs/wp6/FEATURE_SCHEMA.md` (topics, QoS, payloads).
- REST : `POST /api/v1/mesures` (lots), `POST /api/v1/inference`
  (même JSON que `edge/fenetre`), `GET /api/v1/modeles/{v}`,
  `GET /api/v1/tests`.
- Modèles : un seul MLP Pipeline aux 3 étages ; int8 côté Edge.

## Sécurité (WP4, inchangée)

- `allow_anonymous false`, `passwd` par rôle, ACL par topic
  (`edge/#` write, `fog/#` read pour edge09 ; `fog09` readwrite ;
  `dashboard09` read + `fog/commande` write).
- TLS 8883 préparé (commenté dans `mosquitto.conf`, certificats via
  `scripts/setup/`).
