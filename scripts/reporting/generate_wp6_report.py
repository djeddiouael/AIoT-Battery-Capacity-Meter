"""Genere le compte rendu PDF final WP6 + integration - Equipe 09.

Produit : reports/wp6/Compte_Rendu_Final_WP6_Integration.pdf
Reproductible : python scripts/reporting/generate_wp6_report.py
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "wp6" / "Compte_Rendu_Final_WP6_Integration.pdf"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1c", parent=styles["Heading1"], fontSize=13, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#1a3a6b"))
H2 = ParagraphStyle("H2c", parent=styles["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1a3a6b"))
BODY = ParagraphStyle("Bodyc", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=4)
SMALL = ParagraphStyle("Smallc", parent=BODY, fontSize=8.5, textColor=colors.HexColor("#444444"))
TITLE = ParagraphStyle("Titlec", parent=styles["Title"], fontSize=16, leading=20, alignment=1, textColor=colors.HexColor("#1a3a6b"))
SUB = ParagraphStyle("Subc", parent=BODY, alignment=1, fontSize=10, textColor=colors.HexColor("#333333"))


def P(text, style=BODY):
    return Paragraph(text, style)


def table(data, widths=None, header=True):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a6b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1a3a6b")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    t.setStyle(TableStyle(style))
    return t


def _img(name, caption, width, ratio=0.62):
    """Image PNG du dossier ai/results/figures + légende, ou rien si absent."""
    path = ROOT / "ai" / "results" / "figures" / name
    if not path.exists():
        return Spacer(1, 1)
    img = Image(str(path), width=width, height=width * ratio)
    img.hAlign = "CENTER"
    return [img, P(caption, SMALL), Spacer(1, 6)]


def build() -> None:
    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title="Compte Rendu Final WP6 - Integration",
        author="Equipe 09 - Battery Capacity Meter",
    )
    el = []

    el.append(P("Lot WP6 - Intégration IA : Edge / Fog / Cloud", TITLE))
    el.append(P("DJEDDI Ouael - Équipe 09 · Master 2 I2A - Systèmes Embarqués et IoT, UMBB", SUB))
    el.append(Spacer(1, 10))

    # ---- Objectif WP6
    el.append(P("1. Objectif du lot WP6", H1))
    el.append(P("Constituer un jeu de données SoH, entraîner et comparer des modèles "
                "(baseline + avancé), les compresser pour le déploiement Edge (TinyML), "
                "les intégrer aux couches Fog et Cloud existantes, et comparer les trois "
                "scénarios de placement de l'inférence : S1 Cloud, S2 Fog, S3 Edge."))

    # ---- Dataset
    el.append(P("2. Dataset (WP6.1)", H1))
    el.append(P("<b>Source : jeu 100 % simulé</b>, généré par un modèle physique "
                "documenté (courbe OCV Li-ion, résistance interne et polarisation "
                "croissantes avec le vieillissement, auto-chauffement, bruit capteurs, "
                "coupure à 3,00 V). Aucune décharge réelle n'était disponible : le banc "
                "n'a produit que des tests Wokwi à potentiomètres, déclarés non "
                "exploitables pour l'entraînement."))
    el.append(table(
        [
            ["Indicateur", "Valeur"],
            ["Échantillons", "1600 (1 par test de décharge)"],
            ["Cellules simulées", "800 (split par cellule — anti-fuite)"],
            ["Split", "train 1120 / val 240 / test 240"],
            ["Features", "v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c (fenêtre 180 s)"],
            ["Label", "soh_pct = Q_mesurée / 4800 mAh × 100"],
            ["Distribution SoH", "min 44,6 % · moy 71,5 % · max 99,7 %"],
            ["États (seuils 80/50)", "saine 537 · dégradée 929 · morte 134"],
        ],
        widths=[5 * cm, 10 * cm],
    ))
    el.append(P("Statistiques descriptives des features (dataset traité) :", SMALL))
    el.append(table(
        [
            ["Feature", "Unité", "Min", "Moyenne", "Max"],
            ["v_debut", "V", "4,03", "4,12", "4,18"],
            ["v_fin", "V", "3,95", "4,09", "4,16"],
            ["pente_mv_min", "mV/min", "−26,8", "−11,1", "−2,7"],
            ["i_moy_ma", "mA", "300", "551", "799"],
            ["t_max_c", "°C", "15,9", "27,0", "38,9"],
            ["soh_pct (label)", "%", "44,6", "71,5", "99,7"],
        ],
        widths=[3.4 * cm, 2.2 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm],
    ))
    el.append(P("Nettoyage : 0 NaN, 0 doublon, 0 rejet physique après calibrage "
                "(voir ai/dataset/processed/dataset_meta.json). Corrélations "
                "feature/SoH : pente_mv_min r=0{,}46, v_fin r=0{,}44, v_debut "
                "r=0{,}33 — signal modéré mais suffisant pour la régression "
                "non linéaire (figure EDA ci-dessous).", SMALL))
    el.extend(_img("dataset_eda.png", "Figure 5 — EDA : distribution du SoH et corrélations des features.", 14 * cm))

    # ---- Modeles
    el.append(P("3. Modèles et évaluation (WP6.2)", H1))
    el.append(table(
        [
            ["Modèle", "Type", "MAE (pts SoH)", "RMSE", "R²", "Acc. état"],
            ["Référence", "Régression linéaire", "8,00", "9,73", "0,574", "0,771"],
            ["Baseline", "Random Forest (200 arbres)", "7,76", "9,81", "0,567", "0,779"],
            ["Avancé", "MLP Pipeline 5-64-32-1 (relu)", "7,66", "9,62", "0,584", "0,771"],
            ["Edge", "MLP INT8 (quantifié)", "7,68", "—", "—", "0,763"],
        ],
        widths=[2.4 * cm, 6.4 * cm, 2.4 * cm, 1.8 * cm, 1.6 * cm, 1.8 * cm],
    ))
    el.append(P("Le MLP est déployé à l'identique sur Fog et Cloud ; sa version "
                "quantifiée int8 est embarquée côté Edge. L'écart avec la baseline est "
                "faible : toutes les classes de modèles testées plafonnent vers "
                "MAE ≈ 7,7, ce qui indique une <b>limite d'information des 5 features "
                "sur 180 s</b> plutôt qu'un défaut d'algorithme. L'utilité système "
                "reste le passage de >1 h de décharge complète à une estimation à "
                "180 s."))

    el.append(P("Résultats détaillés sur le jeu de test (240 fenêtres, cellules "
                "jamais vues à l'entraînement) :", SMALL))
    for img_name, cap, w in [
        ("soh_pred_vs_true.png",
         "Figure 7 — SoH prédit vs SoH réel : nuage RF (haut) et MLP (bas).", 14 * cm),
        ("mlp_residuals.png",
         "Figure 8 — Distribution des résidus MLP (test) : quasi-symétrique, σ ≈ 7 pts.", 8.5 * cm),
        ("confusion_matrix_mlp.png",
         "Figure 9 — Matrice de confusion des états santé (seuils 80/50 %).", 8.5 * cm),
        ("mae_comparison.png",
         "Figure 10 — MAE comparé : linéaire, Random Forest, MLP, int8.", 8.5 * cm),
    ]:
        el.extend(_img(img_name, cap, w))
    el.append(P("Échantillon des prédictions de test "
                "(ai/results/predictions/test_predictions.csv, 240 lignes) :", SMALL))
    el.append(table(
        [
            ["cell_id", "soh_réel %", "soh_MLP %", "soh_RF %", "état réel", "état MLP"],
            ["sim_cell_0002_t0", "62,6", "73,1", "77,6", "dégradée", "dégradée"],
            ["sim_cell_0007_t1", "65,7", "62,8", "63,2", "dégradée", "dégradée"],
            ["sim_cell_0029_t0", "87,2", "87,4", "81,2", "saine", "saine"],
            ["sim_cell_0029_t1", "86,5", "84,4", "91,5", "saine", "saine"],
            ["sim_cell_0039_t0", "49,2", "67,9", "61,7", "morte", "dégradée"],
            ["sim_cell_0039_t1", "48,7", "54,1", "56,0", "morte", "dégradée"],
        ],
        widths=[2.9 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 2.3 * cm, 2.4 * cm],
    ))

    el.append(P("Classification des états de santé (seuils : ≥80 % saine, "
                "50–80 % dégradée, <50 % morte — seuils métier usuels, cf. "
                "docs/wp6/LIMITATIONS_AND_ASSUMPTIONS.md) :", SMALL))
    el.append(table(
        [
            ["Modèle", "Accuracy", "Précision macro", "Rappel macro", "F1 macro"],
            ["Régression linéaire", "0,771", "0,752", "0,651", "0,686"],
            ["Random Forest", "0,779", "0,840", "0,585", "0,605"],
            ["MLP (avancé)", "0,771", "0,835", "0,586", "0,625"],
        ],
        widths=[4.5 * cm, 2.6 * cm, 3 * cm, 2.7 * cm, 2.7 * cm],
    ))
    el.append(P("Matrice de confusion MLP (lignes = état réel, colonnes = état "
                "prédit ; classes : saine / dégradée / morte) :", SMALL))
    el.append(table(
        [
            ["réel \\ prédit", "saine", "dégradée", "morte"],
            ["saine (74)", "50", "24", "0"],
            ["dégradée (152)", "20", "132", "0"],
            ["morte (14)", "0", "11", "3"],
        ],
        widths=[4.5 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm],
    ))
    el.append(P("Configuration d'entraînement MLP : Pipeline StandardScaler → "
                "MLPRegressor(64, 32) ReLU, α=1e-4, lr=1e-3, early stopping "
                "(patience 60) convergé à l'itération 442 ; 2 497 paramètres ; "
                "seed=42. Durée d'entraînement ≈ quelques secondes sur CPU.", SMALL))

    # ---- Quantification
    el.append(P("4. Compression et Edge (WP6.3)", H1))
    el.append(table(
        [
            ["Métrique", "float32", "int8", "Gain"],
            ["Poids modèle", "9 988 o", "2 788 o", "−72 %"],
            ["MAE test", "7,664", "7,676", "+0,012 pt"],
            ["Écart max prédiction", "—", "0,371 pt", "—"],
            ["Fichier .npz", "—", "6 138 o", "—"],
            ["En-tête C99", "—", "12 644 o", "—"],
            ["Paramètres", "2 497", "2 497", "—"],
        ],
        widths=[5 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm],
    ))
    el.append(P("Quantification INT8 symétrique par tenseur (weight-only), biais et "
                "normalisation en float32. Artefacts C99 générés dans "
                "<font face='Courier'>edge/src/</font> : model_edge_int8.h, "
                "soh_inference.h, test_data.h (rejeu Annexe F.6). "
                "<b>Vérifié sur ESP32</b> (simulateur Wokwi, firmware/esp32/"
                "wokwi_soh_test) : rejeu des 200 vecteurs de test → MAE vs "
                "attendu = 0,000 pt, erreur max = 0,001 pt, 200/200 dans ±0,5 ; "
                "latence mesurée ≈ 2,3 ms/inférence. Reste à confirmer sur "
                "matériel ESP32 physique."))
    el.extend(_img("wokwi_esp32_serial.png",
                   "Figure 6 — Exécution réelle sur ESP32 (Wokwi) : rejeu des 200 "
                   "vecteurs int8 → MAE = 0,000 pt, 200/200 dans ±0,5, latence ≈ 2,3 ms.",
                   14 * cm, ratio=657 / 937))

    # ---- Integration
    el.append(P("5. Intégration WP4/WP5 ↔ WP6", H1))
    el.append(P("<b>Correctifs rétro-compatibles apportés au travail de WP4/WP5 "
                "(SLIMANI Rabah) pour accueillir WP6 :</b>"))
    for txt in [
        "<b>Contrat de features unifié</b> : le firmware publiait i_moy en ampères "
        "et t_max ; le contrat WP6 exige i_moy_ma (mA) et t_max_c. Le schéma canonique "
        "est désormais unique (ai/src/features/schema.py) ; fog_service.py et "
        "cloud/app.py acceptent les deux formes (alias i_moy×1000, t_max).",
        "<b>Validation des entrées</b> : payload incomplet ou hors bornes → HTTP 422 "
        "(Cloud) et rejet loggé (Fog), au lieu de valeurs par défaut silencieuses.",
        "<b>Endpoint modèles réparé</b> : GET /api/v1/modeles/{version} cherchait "
        "model_fog_*.joblib inexistants → sert désormais model_cloud.joblib "
        "(latest/cloud) et model_fog.joblib (fog), avec GET /api/v1/modeles.",
        "<b>dashboard_matplotlib.py recréé</b> : cité dans le CR Jalon 3 mais absent "
        "du ZIP ; relu fog_battery.db et produit les 4 courbes + SoH.",
        "<b>Firmware</b> : payload edge/fenetre migré au schéma canonique "
        "(i_moy_ma, t_max_c, ts ajouté) — inchangé sinon.",
    ]:
        el.append(P("• " + txt))
    el.append(P("Contrat de features — exemple réel échangé en test E2E "
                "(topic <font face='Courier'>m2i2a/equipe09/edge/fenetre</font>, "
                "QoS 1) :", SMALL))
    el.append(P("<font face='Courier' size=8>{\"v_debut\":4.12,\"v_fin\":4.05,"
                "\"pente_mv_min\":-11.2,\"i_moy_ma\":550,\"t_max_c\":28.4,"
                "\"ts\":1766430000}</font>", SMALL))
    el.append(P("Réponse Cloud <font face='Courier'>POST /api/v1/inference</font> "
                "et publication Fog <font face='Courier'>m2i2a/equipe09/fog/soh</font> :", SMALL))
    el.append(P("<font face='Courier' size=8>{\"soh_pct\":54.33,\"etat\":"
                "\"degradee\",\"scenario\":\"fog_ml\",\"ts\":...}</font>", SMALL))

    # ---- E2E
    el.append(P("6. Vérification de bout en bout (mesurée)", H1))
    el.append(P("Chaîne exécutée réellement : broker MQTT (amqtt local, Docker "
                "indisponible) + fog_service.py + API FastAPI + simulateur Edge. "
                "Résultats : 10 télémétries + état + fenêtre en SQLite Fog ; "
                "inférence S2 fog_ml et S1 cloud_ml = 54,33 % ; synchro REST vers "
                "Cloud confirmée ; payload legacy → même prédiction ; payload "
                "invalide → 422 ; edge/soh S3 archivé."))
    el.append(table(
        [
            ["Test", "Résultat"],
            ["pytest ai/tests tests", "31 passed"],
            ["Dataset (taille, ranges, anti-fuite)", "OK — 1600 échantillons, 0 cellule partagée"],
            ["Schéma features canonique + legacy", "OK"],
            ["Modèles joblib + npz int8", "OK — copies Fog/Cloud identiques"],
            ["API Cloud (TestClient)", "OK — health, inference, 422, modeles"],
            ["MQTT pub/sub", "OK (broker requis, sinon skip)"],
        ],
        widths=[7 * cm, 8 * cm],
    ))
    el.append(P("Latences d'inférence mesurées sur PC (moyenne sur 200 appels, "
                "même jeu de test) et volumes MQTT observés :", SMALL))
    el.append(table(
        [
            ["Chemin", "Latence", "Taille msg", "Source"],
            ["MLP float32 (Pipeline sklearn)", "0,177 ms", "~119 o JSON", "[M] PC"],
            ["Random Forest (200 arbres)", "~27 ms", "—", "[M] PC"],
            ["MLP int8 (miroir numpy, ops identiques)", "0,0167 ms", "—", "[M] PC"],
            ["MLP int8 sur ESP32 (Wokwi)", "≈2 317 µs", "—", "[M] simulateur ESP32"],
            ["Message edge/fenetre", "—", "~119–136 o", "[M] capture"],
        ],
        widths=[5.4 * cm, 3.4 * cm, 2.6 * cm, 2.6 * cm],
    ))

    # ---- Scenario comparison
    el.append(P("7. Comparaison des scénarios S1/S2/S3", H1))
    el.append(P("Données complètes : ai/results/comparisons/scenario_comparison.csv "
                "(mêmes données de test, mêmes conditions — seuls le point "
                "d'inférence et le transport changent). Étiquettes : "
                "[M] mesuré, [I] indicatif simulateur, [E] estimé.", SMALL))
    el.append(table(
        [
            ["Critère", "S1 Cloud", "S2 Fog", "S3 Edge"],
            ["MAE SoH (test 240)", "7,664 [M]", "7,664 [M]", "7,676 int8 [M]"],
            ["Taille modèle", "80 378 o joblib", "80 378 o joblib", "~3 300 o int8"],
            ["Latence inférence", "0,177 ms + réseau", "0,177 ms PC", "≈2,3 ms ESP32 (Wokwi) [M]"],
            ["Trafic montant estimé", "~8,2 Ko/min [E]", "~8,2 Ko/min [E]", "réduit + edge/soh 102 o [E]"],
            ["Robustesse hors-ligne", "aucune (dépend Cloud)", "buffer SQLite synced", "complète (local)"],
            ["Coût infrastructure", "Cloud requis", "1 PC Fog", "minimal"],
        ],
        widths=[3.4 * cm, 3.9 * cm, 3.9 * cm, 3.9 * cm],
        header=True,
    ))
    el.extend(_img("scenario_comparison.png",
                   "Figure 11 — Comparaison visuelle : MAE, taille modèle et latence d'inférence par scénario.",
                   14 * cm))
    el.append(P("Recommandation : <b>S2 Fog</b> comme placement principal (bon "
                "compromis latence/robustesse/coût), S3 pour la décision critique "
                "et S1 pour la supervision et le ré-entraînement — ce qui correspond "
                "à l'architecture hybride déjà déployée."))

    # ---- Limitations
    el.append(P("8. Limites et honnêteté scientifique", H1))
    for txt in [
        "Dataset 100 % simulé : métriques indicatives, à re-mesurer sur décharges réelles.",
        "MAE ≈ 7,7 pts de SoH : limite des 5 features sur 180 s, pas du modèle.",
        "Inférence Edge vérifiée sur simulateur Wokwi (ESP32) : MAE int8 = 0,000 pt "
        "sur 200 vecteurs, latence ≈ 2,3 ms ; confirmation sur matériel physique restante.",
        "Énergie et trafic Edge = estimations [E] ; E2E MQTT+REST = mesuré [M].",
        "Mosquitto+ACL+TLS non rejoué (Docker éteint) : amqtt anonyme en substitut de test ; "
        "la sécurité E5 reste prouvée par le CR Jalon 3.",
    ]:
        el.append(P("• " + txt))

    # ---- Annexe : planning
    el.append(P("Annexe - Planification", H1))
    el.extend(_img("gantt_planification.png",
                   "Figure 12 — Diagramme de Gantt du projet (planification des lots WP4 à WP6).",
                   15 * cm, ratio=657 / 937))

    doc.build(el)
    print(f"PDF généré : {OUT}")


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build()
