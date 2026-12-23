# Script PowerShell de securisation Mosquitto (Windows / Docker Desktop) - Equipe 09
$ErrorActionPreference = "Stop"

$ConfDir = Resolve-Path (Join-Path $PSScriptRoot "..\fog\mosquitto\config")
$CertsDir = Join-Path $ConfDir "certs"
New-Item -ItemType Directory -Force -Path $CertsDir | Out-Null

$EdgePass = if ($env:EDGE_MQTT_PASS) { $env:EDGE_MQTT_PASS } else { "EdgePass09!" }
$FogPass  = if ($env:FOG_MQTT_PASS)  { $env:FOG_MQTT_PASS }  else { "FogPass09!" }
$DashPass = if ($env:DASH_MQTT_PASS) { $env:DASH_MQTT_PASS } else { "DashPass09!" }

Write-Host "[1/2] Generation du fichier passwd Mosquitto..."
New-Item -ItemType File -Force -Path (Join-Path $ConfDir "passwd") | Out-Null
docker run --rm -v "${ConfDir}:/mosquitto/config" eclipse-mosquitto:2 `
  sh -c "mosquitto_passwd -b -c /mosquitto/config/passwd edge09 '$EdgePass' && mosquitto_passwd -b /mosquitto/config/passwd fog09 '$FogPass' && mosquitto_passwd -b /mosquitto/config/passwd dashboard09 '$DashPass'"

Write-Host "[2/2] Generation des certificats TLS via conteneur Alpine + OpenSSL..."
docker run --rm -v "${CertsDir}:/certs" alpine:3.20 sh -c "apk add --no-cache openssl >/dev/null && \
  openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /certs/ca.key -out /certs/ca.crt -subj '/C=DZ/ST=Boumerdes/L=Boumerdes/O=UMBB-M2I2A-Equipe09/CN=Equipe09-CA' && \
  openssl genrsa -out /certs/server.key 2048 && \
  openssl req -new -key /certs/server.key -out /certs/server.csr -subj '/C=DZ/ST=Boumerdes/L=Boumerdes/O=UMBB-M2I2A-Equipe09/CN=mosquitto' && \
  openssl x509 -req -in /certs/server.csr -CA /certs/ca.crt -CAkey /certs/ca.key -CAcreateserial -out /certs/server.crt -days 365"

Write-Host "Termine ! Utilisateurs crees : edge09, fog09, dashboard09."
