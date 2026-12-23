#pragma once
/*
 * Module MQTT natif ESP-IDF pour ESP32 (Arduino-ESP32) - Equipe 09
 * Avantage vs PubSubClient : supporte QoS 1 en publication, messages retained et TLS.
 * Aucun mot de passe en dur : utiliser un fichier secrets.h non commite sur GitHub.
 */

#include <WiFi.h>
#include "mqtt_client.h"

#define TOPIC_TELEMETRIE "m2i2a/equipe09/edge/telemetrie"
#define TOPIC_ETAT       "m2i2a/equipe09/edge/etat"
#define TOPIC_FENETRE    "m2i2a/equipe09/edge/fenetre"
#define TOPIC_EDGE_SOH   "m2i2a/equipe09/edge/soh"
#define TOPIC_FOG_SOH    "m2i2a/equipe09/fog/soh"
#define TOPIC_COMMANDE   "m2i2a/equipe09/fog/commande"

static esp_mqtt_client_handle_t mqtt_client = nullptr;
static volatile bool mqtt_connected = false;

// Callback a definir dans sketch.ino pour traiter les commandes ("demarrer", "arreter", "raz")
extern void onMqttCommandReceived(const char* topic, const char* payload, int len);

static void mqtt_event_handler(void* handler_args, esp_event_base_t base, int32_t event_id, void* event_data) {
    esp_mqtt_event_handle_t event = (esp_mqtt_event_handle_t)event_data;
    switch ((esp_mqtt_event_id_t)event_id) {
        case MQTT_EVENT_CONNECTED:
            mqtt_connected = true;
            esp_mqtt_client_subscribe(mqtt_client, TOPIC_COMMANDE, 1);
            esp_mqtt_client_subscribe(mqtt_client, TOPIC_FOG_SOH, 1);
            break;
        case MQTT_EVENT_DISCONNECTED:
            mqtt_connected = false;
            break;
        case MQTT_EVENT_DATA:
            onMqttCommandReceived(event->topic, event->data, event->data_len);
            break;
        default:
            break;
    }
}

inline void initMqttEquipe09(const char* broker_uri, const char* username, const char* password, const char* ca_pem = nullptr) {
    esp_mqtt_client_config_t cfg = {};
    cfg.broker.address.uri = broker_uri; // ex: "mqtt://broker.emqx.io:1883" ou "mqtts://xxxx.s1.eu.hivemq.cloud:8883"
    cfg.credentials.client_id = "esp32-equipe09-edge";
    if (username && strlen(username) > 0) {
        cfg.credentials.username = username;
        cfg.credentials.authentication.password = password;
    }
    if (ca_pem != nullptr) {
        cfg.broker.verification.certificate = ca_pem;
    }

    mqtt_client = esp_mqtt_client_init(&cfg);
    esp_mqtt_client_register_event(mqtt_client, MQTT_EVENT_ANY, mqtt_event_handler, nullptr);
    esp_mqtt_client_start(mqtt_client);
}

inline bool publishQoS1(const char* topic, const char* json_payload, bool retain = false) {
    if (!mqtt_connected || mqtt_client == nullptr) return false;
    int msg_id = esp_mqtt_client_publish(mqtt_client, topic, json_payload, 0, 1, retain ? 1 : 0);
    return msg_id >= 0;
}
