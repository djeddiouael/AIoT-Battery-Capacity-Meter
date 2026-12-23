// Test Edge AI SoH sur ESP32 - Equipe 09 (WP6.3)
// Rejeu des 200 vecteurs de test int8 + mesure de latence.
// Wokwi : creer un projet ESP32, ajouter ce sketch + les 3 headers
// (model_edge_int8.h, soh_inference.h, test_data.h) en onglets, puis Run.
#include <Arduino.h>
#include <math.h>
#include <string.h>
#include <pgmspace.h>

#include "soh_inference.h"
#include "test_data.h"

void setup() {
  Serial.begin(115200);
  delay(500);

  Serial.println("=== Edge SoH int8 - test ESP32 (Wokwi) ===");
  Serial.printf("Poids int8 : %u octets\n",
      (unsigned)(320 + 2048 + 32));  // w0 5x64 + w1 64x32 + w2 32x1

  // Exemple unitaire
  float x0[SOH_N_FEATURES] = {4.12f, 4.05f, -11.2f, 550.0f, 28.4f};
  float y0 = soh_predict_edge(x0);
  Serial.printf("Exemple features -> SoH = %.2f %%\n", y0);

  // Rejeu complet : 200 echantillons du jeu de test WP6
  float sum_err = 0.0f, max_err = 0.0f;
  unsigned long t_total = 0, t_max = 0;
  int n_ok = 0;

  for (int i = 0; i < SOH_TEST_NS; i++) {
    float x[SOH_N_FEATURES];
    float y_att;
    memcpy(x, SOH_X_TEST[i], sizeof(x));      // PROGMEM -> RAM (flash mappee ESP32)
    memcpy(&y_att, &SOH_Y_EXPECTED[i], sizeof(float));

    unsigned long t0 = micros();
    float y = soh_predict_edge(x);
    unsigned long dt = micros() - t0;

    t_total += dt;
    if (dt > t_max) t_max = dt;

    float e = fabsf(y - y_att);
    sum_err += e;
    if (e > max_err) max_err = e;
    if (e <= 0.5f) n_ok++;
  }

  Serial.printf("Rejeu %d echantillons :\n", SOH_TEST_NS);
  Serial.printf("  MAE vs attendu = %.3f pts SoH\n", sum_err / SOH_TEST_NS);
  Serial.printf("  Erreur max     = %.3f pts SoH\n", max_err);
  Serial.printf("  Dans +/-0.5    = %d/%d\n", n_ok, SOH_TEST_NS);
  Serial.printf("  Latence moy.   = %.1f us/inference\n", (float)t_total / SOH_TEST_NS);
  Serial.printf("  Latence max    = %lu us\n", t_max);
  Serial.println("=== Fin du test ===");
}

void loop() {
  // exemple periodique : une inference toutes les 5 s
  static float demo[SOH_N_FEATURES] = {4.12f, 4.05f, -11.2f, 550.0f, 28.4f};
  Serial.printf("SoH live = %.2f %%\n", soh_predict_edge(demo));
  delay(5000);
}
