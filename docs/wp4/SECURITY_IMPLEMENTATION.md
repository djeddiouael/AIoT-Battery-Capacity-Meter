# WP4 — Implémentation de la sécurité MQTT (Mosquitto)

Équipe 09 — Battery Capacity Meter. Exigence **E5** du cahier des charges :
authentification, contrôle d'accès (ACL) et chiffrement TLS sur le broker MQTT.

> **Statut : VALIDÉ EN LIVE** — les 23 tests de
> `scripts/wp4/test_mqtt_security_live.py` passent contre un vrai broker
> Mosquitto 2.1.4 en conteneur Docker (voir `SECURITY_TEST_REPORT.md`).

## 1. Architecture de sécurité

```
                         ┌─────────────────────────────┐
   ESP32 Edge ──────────►│  Mosquitto 2.1.4 (Docker)   │
   (edge09)              │  ├─ :1883  MQTT clair       │
                         │  └─ :8883  MQTTS (TLS 1.x)  │
   Fog service ─────────►│  password_file + acl_file   │
   (fog09)               └─────────────────────────────┘
   Dashboard Node-RED ──►        │
   (dashboard09)                 ▼
                        m2i2a/equipe09/{edge,fog}/#
```

Trois couches de défense, toutes actives simultanément sur chaque listener :

1. **Authentification** — `allow_anonymous false` + `password_file`
   (hachage PBKDF2-SHA512, format `$7$` Mosquitto).
2. **Autorisation** — `acl_file` en least-privilege par utilisateur.
3. **Confidentialité/intégrité** — listener TLS 8883 avec certificats
   X.509 signés par une CA d'équipe (auto-signée, usage labo).

## 2. Configuration

Fichier : `fog/mosquitto/config/mosquitto.conf`

```conf
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl

listener 1883            # MQTT clair — réseau local / tests
protocol mqtt

listener 8883            # MQTTS — TLS
protocol mqtt
cafile    /mosquitto/config/certs/ca.crt
certfile  /mosquitto/config/certs/server.crt
keyfile   /mosquitto/config/certs/server.key
require_certificate false   # auth par login/mot de passe, pas par cert client
```

- `password_file` et `certs/` sont **gitignorés** (`.gitignore` lignes 2-3) :
  aucun secret n'est commité. Les mots de passe ci-dessous sont les valeurs de
  développement par défaut, surchargeables par variables d'environnement
  (`EDGE_MQTT_PASS`, `FOG_MQTT_PASS`, `DASH_MQTT_PASS`).
- Génération : `scripts/setup/setup_security.sh` (corrigé : chemin
  `../../fog/...`, `rm -f` avant `mosquitto_passwd -c`, `MSYS_NO_PATHCONV`
  pour OpenSSL sous Git Bash, `cygpath` pour les chemins Windows).
- Équivalent Windows : `scripts/setup/setup_security.ps1`.

### Comptes

| Utilisateur    | Rôle                | Mot de passe défaut |
|----------------|---------------------|---------------------|
| `edge09`       | Publie Edge (ESP32) | `EdgePass09!`       |
| `fog09`        | Service Fog         | `FogPass09!`        |
| `dashboard09`  | Node-RED dashboard  | `DashPass09!`       |

### Certificats TLS (`fog/mosquitto/config/certs/`)

| Fichier         | Rôle                                        |
|-----------------|---------------------------------------------|
| `ca.key/crt`    | Autorité de certification de l'équipe (CA)  |
| `server.key/crt`| Certificat serveur `CN=mosquitto`, signé CA |
| `server.csr`    | CSR (archive)                               |

Durée de validité : 365 jours. Le certificat serveur n'a pas de SAN ; les
clients de test désactivent la vérification du hostname mais **exigent la
chaîne CA** (`check_hostname=False`, `verify_mode=CERT_REQUIRED` via
`load_verify_locations(ca.crt)`).

## 3. Matrice ACL (least privilege)

Racine des topics : `m2i2a/equipe09/`

| Utilisateur    | Publish autorisé              | Subscribe autorisé           |
|----------------|-------------------------------|------------------------------|
| `edge09`       | `edge/#`                      | `fog/#`                      |
| `fog09`        | `#` (tout)                    | `#` (tout)                   |
| `dashboard09`  | `fog/commande` (uniquement)   | `#` (tout)                   |

Fichier : `fog/mosquitto/config/acl`

```
user edge09
topic write m2i2a/equipe09/edge/#
topic read  m2i2a/equipe09/fog/#

user fog09
topic readwrite m2i2a/equipe09/#

user dashboard09
topic read  m2i2a/equipe09/#
topic write m2i2a/equipe09/fog/commande
```

### Sémantique Mosquitto constatée en live

- **Publish** : refusé = message non routé (vérifié par absence de livraison).
- **Subscribe** : Mosquitto peut accorder le SUBACK sur un filtre `write`
  (ex. `edge/#` pour edge09), mais **filtre la livraison message par message**
  selon l'ACL `read`. Le critère de sécurité réel est donc la **livraison**,
  pas le code retour SUBACK — le script de test vérifie les deux.

## 4. Mapping ports

| Port hôte | Port conteneur | Protocole | Usage                        |
|-----------|----------------|-----------|------------------------------|
| 1883      | 1883           | MQTT      | Réseau local, tests, Edge    |
| 18883     | 8883           | MQTTS     | TLS (8883 hôte exclu Windows)|

> Sur un hôte Linux standard, mapper `8883:8883`. Sur cette machine Windows,
> le port 8883 est dans une plage d'exclusion administrée et déjà occupé —
> d'où `18883:8883` dans `fog/docker-compose.yml`.

## 5. Limites assumées

- **MQTT clair (1883) reste actif** : nécessaire pour le réseau local Docker et
  les tests ; en production, le restreindre au LAN ou le désactiver.
- **Pas de certificat client** (`require_certificate false`) : l'authentification
  repose sur login/mot de passe. Activer `require_certificate true` + certificats
  clients pour du mTLS complet.
- **CA auto-signée** : acceptable en labo ; en production utiliser une CA
  interne ou publique.
- **Secrets par défaut dans le code** (valeurs de dev) : surchargeables par
  variables d'environnement ; à changer avant tout déploiement réel.
- Mots de passe hashés PBKDF2 côté broker, mais les clients (fog-service,
  nodered flows) contiennent les secrets en clair — standard pour MQTT,
  à protéger au niveau de l'hôte.
