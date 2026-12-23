# WP4 — Rapport de tests de sécurité live (Mosquitto réel)

Équipe 09 — Battery Capacity Meter. Exigence **E5**.

> **VERIFIED LIVE** — exécuté le 22/12/2026 contre Mosquitto **2.1.4**
> (`eclipse-mosquitto:2` sous Docker Desktop 29.8.0), authentification
> `password_file` + `acl_file` + listeners MQTT (1883) et MQTTS (8883→18883).

## 1. Environnement de test

```bash
cd fog
docker compose up -d mosquitto     # démarre eq09_mosquitto
cd ..
python scripts/wp4/test_mqtt_security_live.py
```

Pré-requis : `scripts/setup/setup_security.sh` exécuté (passwd + certificats).
Sortie complète archivée : `ai/results/wp4_security_live.txt`.

**Résultat : 23/23 PASS, 0 FAIL** (code retour 0).

## 2. Résultats détaillés

### A. Authentification

| Test | Attendu | Résultat | Détail |
|------|---------|----------|--------|
| A1 | Anonyme refusé | **PASS** | CONNACK `Not authorized` |
| A2 | Mauvais mot de passe refusé | **PASS** | CONNACK `Not authorized` |
| A3 | `edge09` + bon MDP accepté | **PASS** | CONNACK `Success` |
| A4 | Utilisateur inexistant refusé | **PASS** | CONNACK `Not authorized` |

### B. ACL — publication jugée sur la LIVRAISON réelle

Un listener privilégié (`fog09`) souscrit le topic ; le publisher testé publie ;
la réception effective du message décide PASS/FAIL.

| Test | Attendu | Résultat |
|------|---------|----------|
| B1  edge09 → `edge/telemetrie` | livré (autorisé) | **PASS** |
| B2  edge09 → `fog/soh` | non livré (refusé) | **PASS** |
| B3  edge09 souscrit `fog/#` | SUBACK accordé | **PASS** |
| B4  edge09 souscrit `edge/#`, msg publié par fog09 | non livré (pas de `read edge/#`) | **PASS** |
| B5  fog09 → `fog/soh` | livré | **PASS** |
| B6  fog09 → `edge/telemetrie` | livré (readwrite `#`) | **PASS** |
| B7  fog09 souscrit `edge/#` | accordé | **PASS** |
| B8  dashboard09 souscrit `#` | accordé | **PASS** |
| B9  dashboard09 → `fog/commande` | livré | **PASS** |
| B10 dashboard09 → `edge/telemetrie` | non livré (refusé) | **PASS** |
| B11 Contrôle positif : dashboard09 lit `edge/#` et reçoit le message de fog09 | livré | **PASS** |

> **Note méthodologique** : Mosquitto accorde le SUBACK sur `edge/#` pour
> edge09 (le privilège `write` couvre le filtre), mais **bloque la livraison**
> faute d'ACL `read`. B4 le prouve : abonnement accepté, message jamais reçu.
> Le test porte donc sur la livraison, pas sur le code SUBACK.

### C. TLS (MQTTS, port conteneur 8883 → hôte 18883)

| Test | Attendu | Résultat | Détail |
|------|---------|----------|--------|
| C1  TLS + CA équipe + identifiants valides | accepté | **PASS** | CONNACK `Success` |
| C2  TLS + mauvaise CA (`server.crt` comme CA) | rejeté | **PASS** | `SSLCertVerificationError` |
| C3  TLS sans vérification CA (CERT_NONE) | chiffré mais pair non authentifié | INFO | connexion établie — **limite documentée** |
| C4  TLS + mauvais mot de passe | refusé | **PASS** | CONNACK `Not authorized` |
| C5  TLS anonyme | refusé | **PASS** | CONNACK `Not authorized` |
| C6  Plaintext sur le port TLS | refusé | **PASS** | pas de CONNACK MQTT |
| C7  TLS : fog09 → `fog/soh` | livré | **PASS** | ACL identique en TLS |
| C8  TLS : edge09 → `fog/soh` | non livré | **PASS** | ACL identique en TLS |

## 3. Commandes exactes

```bash
# Génération secrets + certificats (idempotent)
bash scripts/setup/setup_security.sh

# Broker réel
cd fog && docker compose up -d mosquitto && cd ..

# Batterie de tests (23 assertions)
python scripts/wp4/test_mqtt_security_live.py
```

Extrait de la sortie réelle (`ai/results/wp4_security_live.txt`) :

```
PASS A1 - Connexion anonyme refusee (allow_anonymous false) [rc=Not authorized]
PASS A3 - edge09 + bon mot de passe accepte [rc=Success]
PASS B2 - edge09 publie fog/soh (non livre = refuse)
PASS B4 - edge09 souscrit edge/# : message edge NON livre (ACL read)
PASS B10 - dashboard09 publie edge/telemetrie (non livre = refuse)
PASS C1 - TLS + CA de confiance + credentials valides (accepte) [rc=Success]
PASS C2 - TLS + mauvaise CA (rejet) [rc=EXC:SSLCertVerificationError]
PASS C6 - Plaintext sur port TLS 8883 (refuse) [rc=None]
=== RESUME : 23/23 PASS, 0 FAIL ===
```

## 4. Ce qui est prouvé / ce qui ne l'est pas

**Prouvé en live :**
- `allow_anonymous false` effectif (A1, C5).
- Authentification par `password_file` (A2–A4, C4).
- ACL least-privilege sur publish **et** subscribe, en MQTT et en MQTTS
  (B1–B11, C7–C8).
- TLS fonctionnel avec CA interne : bonne CA acceptée, mauvaise CA rejetée,
  plaintext refusé sur le port TLS (C1, C2, C6).

**Non couvert / limites :**
- mTLS (certificat client obligatoire) : `require_certificate false` — non testé.
- Révocation/rotation des certificats : hors scope.
- Le listener 1883 en clair reste ouvert (choix documenté, LAN de labo).
- Tests depuis l'ESP32 physique : **BLOCKED** (pas de matériel) — le client
  MQTT de la telemetrie passe par `firmware/esp32/edge_mqtt_esp32.h` en
  simulation Wokwi uniquement.
- Firmwares Node-RED/ESP32 utilisent les credentials par défaut : acceptable
  en dev, à externaliser en production.
