// Inference SoH Edge - Equipe 09 (WP6.3)
// C99 portable, compatible Arduino/ESP32. N'utilise que des float32.
// Entree : les 5 features canoniques (voir ai/src/features/schema.py) :
//   x[0]=v_debut[V] x[1]=v_fin[V] x[2]=pente_mv_min x[3]=i_moy_ma x[4]=t_max_c
// Sortie : estimation SoH en % (0-100), non bornee strictement (le pipeline
//          sklearn ne borne pas ; le clipping 0-105 est applique ici).
#pragma once
#include "model_edge_int8.h"

static inline float soh_dense(const float *x, int in_dim, int out_dim,
                              const int8_t *w_q, float w_scale,
                              const float *b, float *out) {
    for (int j = 0; j < out_dim; j++) {
        float acc = b[j];
        for (int i = 0; i < in_dim; i++) {
            acc += x[i] * ((float)w_q[i * out_dim + j] * w_scale);
        }
        out[j] = acc;
    }
    return 0.0f;
}

// Retourne le SoH estime en %. Buffer de travail : 2 * 64 floats (~512 o).
static inline float soh_predict_edge(const float x_raw[SOH_N_FEATURES]) {
    float ws[64];
    float xs[SOH_N_FEATURES];
    float h1[64];
    float h2[32];
    float y[1];

    // normalisation StandardScaler
    for (int i = 0; i < SOH_N_FEATURES; i++) {
        xs[i] = (x_raw[i] - soh_scaler_mean[i]) / soh_scaler_scale[i];
    }
    // couche 0 : 5 -> 64 + ReLU
    soh_dense(xs, SOH_N_FEATURES, 64, soh_w0_q, soh_w0_scale, soh_b0, h1);
    for (int i = 0; i < 64; i++) h1[i] = h1[i] > 0.0f ? h1[i] : 0.0f;
    // couche 1 : 64 -> 32 + ReLU
    soh_dense(h1, 64, 32, soh_w1_q, soh_w1_scale, soh_b1, h2);
    for (int i = 0; i < 32; i++) h2[i] = h2[i] > 0.0f ? h2[i] : 0.0f;
    // couche 2 : 32 -> 1 (lineaire)
    soh_dense(h2, 32, 1, soh_w2_q, soh_w2_scale, soh_b2, y);

    float soh = y[0];
    if (soh < 0.0f) soh = 0.0f;
    if (soh > 105.0f) soh = 105.0f;
    (void)ws;
    return soh;
}
