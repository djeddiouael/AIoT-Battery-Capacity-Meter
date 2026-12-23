# WP3 — Firmware, RTOS, acquisition (15/11–06/12/2026)

- `simulation/` — instructions Wokwi, chronogramme (`preuves/`) et
  captures d'écran du prototype ESP32.
- `donnees/` — extrait moniteur série + `telemetrie_simulation.csv`
  (simulation à potentiomètres : **ne pas utiliser pour l'entraînement**).

Code : `firmware/esp32/sketch.ino` (4 tâches FreeRTOS : acquisition,
traitement, communication, affichage ; filtre médiane 5 ; coupures de
sécurité ; fenêtre 180 s ; topics MQTT prêts pour WP4).

Statut : **terminé** — prototype validé en simulation.
