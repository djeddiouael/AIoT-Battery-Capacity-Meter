#!/usr/bin/env bash
set -euo pipefail

# Script de securisation Mosquitto (Equipe 09)
# Genere le fichier passwd (edge09, fog09, dashboard09) et les certificats TLS auto-signes

CONF_DIR="$(cd "$(dirname "$0")/../../fog/mosquitto/config" && pwd)"
CERTS_DIR="${CONF_DIR}/certs"
mkdir -p "${CERTS_DIR}"

EDGE_PASS="${EDGE_MQTT_PASS:-EdgePass09!}"
FOG_PASS="${FOG_MQTT_PASS:-FogPass09!}"
DASH_PASS="${DASH_MQTT_PASS:-DashPass09!}"

echo "[1/2] Generation du fichier passwd Mosquitto..."
rm -f "${CONF_DIR}/passwd"
docker run --rm -v "${CONF_DIR}:/mosquitto/config" eclipse-mosquitto:2 \
  sh -c "mosquitto_passwd -b -c /mosquitto/config/passwd edge09 '${EDGE_PASS}' && \
         mosquitto_passwd -b /mosquitto/config/passwd fog09 '${FOG_PASS}' && \
         mosquitto_passwd -b /mosquitto/config/passwd dashboard09 '${DASH_PASS}'"

echo "[2/2] Generation des certificats TLS (CA + serveur) pour le port 8883..."
export MSYS_NO_PATHCONV=1
CERTS_DIR_WIN="${CERTS_DIR}"
if command -v cygpath >/dev/null 2>&1; then
  CERTS_DIR_WIN="$(cygpath -w "${CERTS_DIR}")"
fi
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout "${CERTS_DIR_WIN}/ca.key" \
  -out "${CERTS_DIR_WIN}/ca.crt" \
  -subj "/C=DZ/ST=Boumerdes/L=Boumerdes/O=UMBB-M2I2A-Equipe09/CN=Equipe09-CA"

openssl genrsa -out "${CERTS_DIR_WIN}/server.key" 2048
openssl req -new -key "${CERTS_DIR_WIN}/server.key" \
  -out "${CERTS_DIR_WIN}/server.csr" \
  -subj "/C=DZ/ST=Boumerdes/L=Boumerdes/O=UMBB-M2I2A-Equipe09/CN=mosquitto"

openssl x509 -req -in "${CERTS_DIR_WIN}/server.csr" \
  -CA "${CERTS_DIR_WIN}/ca.crt" -CAkey "${CERTS_DIR_WIN}/ca.key" -CAcreateserial \
  -out "${CERTS_DIR_WIN}/server.crt" -days 365

chmod 644 "${CERTS_DIR}/ca.crt" "${CERTS_DIR}/server.crt"
chmod 600 "${CERTS_DIR}/server.key" "${CERTS_DIR}/ca.key"

echo "Termine ! Pensez a decommenter les lignes TLS (listener 8883) dans fog/mosquitto/config/mosquitto.conf si vous activez MQTTS."
