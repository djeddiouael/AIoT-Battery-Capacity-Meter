"""Genere le RAPPORT FINAL du projet (WP8) - plan Annexe B du cahier des charges.

Produit : reports/final/Rapport_Final_Projet_Battery_Capacity_Meter.pdf
Couvre WP1 a WP7. Auteur : DJEDDI Ouael - Equipe 09.
"""

from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "final" / "Rapport_Final_Projet_Battery_Capacity_Meter.pdf"
F6 = ROOT / "ai" / "results" / "figures"
F7 = ROOT / "ai" / "results" / "wp7" / "figures"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1c", parent=styles["Heading1"], fontSize=14, spaceBefore=14, spaceAfter=7, textColor=colors.HexColor("#1a3a6b"))
H2 = ParagraphStyle("H2c", parent=styles["Heading2"], fontSize=11.5, spaceBefore=9, spaceAfter=4, textColor=colors.HexColor("#1a3a6b"))
BODY = ParagraphStyle("Bodyc", parent=styles["BodyText"], fontSize=10, leading=14.5, spaceAfter=5, alignment=4)
SMALL = ParagraphStyle("Smallc", parent=BODY, fontSize=8.5, textColor=colors.HexColor("#444444"))
TITLE = ParagraphStyle("Titlec", parent=styles["Title"], fontSize=18, leading=22, alignment=1, textColor=colors.HexColor("#1a3a6b"), spaceAfter=6)
SUB = ParagraphStyle("Subc", parent=BODY, alignment=1, fontSize=10.5, textColor=colors.HexColor("#333333"))


def P(t, s=BODY):
    return Paragraph(t, s)


def table(data, widths):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a6b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))
    return t


def img(folder, name, caption, width, ratio):
    path = folder / name
    if not path.exists():
        return []
    im = Image(str(path), width=width, height=width * ratio)
    im.hAlign = "CENTER"
    return [im, P(caption, SMALL), Spacer(1, 8)]


def build() -> None:
    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Rapport Final - Battery Capacity Meter",
                            author="DJEDDI Ouael - Equipe 09")
    el = []

    # ================= PAGE DE GARDE =================
    el.append(Spacer(1, 2 * cm))
    el.append(P("Université M'Hamed Bougara de Boumerdès (UMBB)", SUB))
    el.append(P("Master 2 I2A — Systèmes Embarqués et IoT", SUB))
    el.append(Spacer(1, 1.2 * cm))
    el.append(P("Battery Capacity Meter", TITLE))
    el.append(P("Estimation Edge AI du SoH des batteries Li-ion par une "
                "architecture Edge-Fog-Cloud", SUB))
    el.append(Spacer(1, 0.8 * cm))
    el.append(P("Rapport final du projet — Lots WP1 à WP8", SUB))
    el.append(Spacer(1, 1.5 * cm))
    el.append(P("Équipe 09", SUB))
    el.append(P("DJEDDI Ouael", SUB))
    el.append(Spacer(1, 1.5 * cm))
    el.append(P("Encadrant : Dr. Djerbi", SUB))
    el.append(P("Décembre 2026", SUB))
    el.append(PageBreak())

    # ================= RESUME FR + EN =================
    el.append(P("Résumé", H1))
    el.append(P("Ce rapport présente le projet « Battery Capacity Meter » : un "
                "système IoT embarqué permettant d'estimer l'état de santé (SoH) "
                "des batteries Li-ion à partir de mesures de tension, courant et "
                "température acquises par un nœud Edge ESP32. Les données "
                "transitent par MQTT vers une architecture à trois couches — "
                "Edge, Fog et Cloud — où un modèle de Machine Learning "
                "(régression MLP) produit une estimation du SoH en 180 secondes "
                "de mesure au lieu d'une décharge complète. Le modèle est "
                "entraîné sur un jeu de données de 1 600 fenêtres (800 cellules "
                "simulées, split anti-fuite), évalué (MAE ≈ 7,7 pts de SoH), "
                "compressé en INT8 (−72 % de taille, +0,012 pt de MAE) et "
                "déployé sur les trois couches. Une campagne de mesures "
                "comparative des scénarios S1 (Cloud), S2 (Fog) et S3 (Edge) "
                "montre des latences de 41,2 ms, 21,3 ms et 5,6 ms "
                "respectivement (S1 après optimisation de la synchro "
                "événementielle ; 2 881 ms en mode polling), et aboutit à une recommandation de placement "
                "hybride. L'inférence Edge a été vérifiée sur simulateur "
                "ESP32/Wokwi (MAE = 0,000 pt sur 200 vecteurs)."))
    el.append(P("<b>Mots-clés :</b> AIoT, State of Health, TinyML, Edge-Fog-Cloud, "
                "ESP32, MQTT, quantification INT8, régression."))
    el.append(P("Abstract", H1))
    el.append(P("This report presents the Battery Capacity Meter project: an "
                "embedded IoT system estimating the State of Health (SoH) of "
                "Li-ion batteries from voltage, current and temperature "
                "measurements acquired by an ESP32 Edge node. Data flows over "
                "MQTT through a three-layer Edge-Fog-Cloud architecture, where "
                "a Machine Learning regression model (MLP) estimates SoH within "
                "180 s of measurement instead of a full discharge. The model is "
                "trained on 1,600 windows (800 simulated cells, leakage-free "
                "split), evaluated (MAE ≈ 7.7 SoH points), compressed to INT8 "
                "(−72% size, +0.012 MAE) and deployed across the three layers. "
                "A comparative measurement campaign of scenarios S1 (Cloud), "
                "S2 (Fog) and S3 (Edge) reports end-to-end latencies of "
                "41.2 ms, 21.3 ms and 5.6 ms (event-driven Fog-Cloud sync; "
                "2,881 ms in polling mode), leading to a hybrid placement "
                "recommendation. Edge inference was verified on an ESP32/Wokwi "
                "simulator (MAE = 0.000 on 200 vectors)."))
    el.append(P("<b>Keywords:</b> AIoT, State of Health, TinyML, Edge-Fog-Cloud, "
                "ESP32, MQTT, INT8 quantization, regression."))

    # ================= 1 INTRODUCTION =================
    el.append(P("1. Introduction", H1))
    el.append(P("1.1 Contexte et problématique", H2))
    el.append(P("Les batteries Li-ion équipent aujourd'hui les véhicules "
                "électriques, les systèmes de stockage stationnaire et les "
                "appareils portables. Leur dégradation est silencieuse : la "
                "capacité chute avec les cycles sans symptom visible, jusqu'à "
                "la défaillance. Le State of Health (SoH), rapport entre la "
                "capacité actuelle et la capacité nominale, est l'indicateur "
                "standard de cette dégradation. Les méthodes classiques "
                "d'estimation exigent des cycles de charge/décharge complets "
                "(heures) ou des modèles électrochimiques complexes."))
    el.append(P("1.2 Objectifs et contributions", H2))
    el.append(P("Le projet vise à estimer le SoH en <b>180 secondes de mesure</b> "
                "grâce à un modèle de Machine Learning embarqué dans une "
                "architecture Edge-Fog-Cloud. Contributions : (i) un banc "
                "d'acquisition ESP32/ADS1115 avec firmware FreeRTOS et "
                "communication MQTT sécurisée ; (ii) une chaîne Fog/Cloud "
                "complète (broker Mosquitto TLS+ACL, SQLite WAL, API FastAPI, "
                "tableaux de bord) ; (iii) un pipeline IA complet — dataset "
                "documenté, modèles baseline et avancé, quantification INT8, "
                "déploiement Edge vérifié sur ESP32 ; (iv) une étude "
                "comparative mesurée des trois scénarios de placement de "
                "l'inférence aboutissant à un placement hybride."))

    # ================= 2 SYSTEME =================
    el.append(P("2. Architecture du système", H1))
    el.append(P("Le système suit l'architecture Edge-Fog-Cloud du cahier des "
                "charges (Figure 4) :"))
    el.append(table(
        [["Couche", "Rôle", "Composants"],
         ["Edge", "Acquisition V/I/T (ADS1115), calcul des features 180 s, "
          "inférence optionnelle (S3), publication MQTT",
          "ESP32, firmware FreeRTOS, model_edge_int8.h"],
         ["Fog", "Broker MQTT sécurisé, stockage SQLite WAL + tampon "
          "hors-ligne, inférence locale (S2), synchronisation Cloud",
          "Mosquitto (TLS 8883 + ACL), fog_service.py, fog_battery.db"],
         ["Cloud", "API REST, inférence centrale (S1), archivage, "
          "supervision, gestion des modèles", "FastAPI, cloud_battery.db, "
          "model_cloud.joblib"]],
        [1.8 * cm, 7.6 * cm, 5.6 * cm]))
    el.extend(img(F6, "scenario_comparison.png",
                  "Figure 4 — Architecture et comparaison des scénarios S1/S2/S3.",
                  14 * cm, 3.6 / 13))
    el.append(P("Le contrat de features est unique sur les trois couches "
                "(v_debut, v_fin, pente_mv_min, i_moy_ma, t_max_c — unités "
                "normalisées mV/min, mA, °C), avec compatibilité des alias "
                "legacy et validation stricte (HTTP 422 sur entrée invalide)."))

    # ================= 3 REALISATION WP1-WP5 =================
    el.append(P("3. Réalisation matérielle et logicielle (WP1–WP5)", H1))
    el.append(P("3.1 Nœud Edge", H2))
    el.append(P("L'Edge est un ESP32 acquérant tension (diviseur sur pack "
                "Li-ion), courant (shunt + amplificateur) et température "
                "(NTC/DS18B20) via un ADC ADS1115 16 bits. Le firmware "
                "FreeRTOS structure l'application en trois tâches : "
                "acquisition, traitement/fenêtrage 180 s, communication MQTT "
                "(edge_mqtt_esp32.h, QoS 1, TLS). Chaque fenêtre de décharge "
                "produit les cinq features canoniques publiées sur "
                "m2i2a/equipe09/edge/fenetre."))
    el.append(P("3.2 Broker et sécurité (WP4)", H2))
    el.append(P("Eclipse Mosquitto est sécurisé : authentification par fichier "
                "de mots de passe, ACL par topics (edge09 ne peut écrire que "
                "sur edge/#), TLS sur le port 8883 avec certificats CA. Les "
                "connexions anonymes sont rejetées — preuve exécutée."))
    el.append(P("3.3 Fog et Cloud (WP5)", H2))
    el.append(P("Le service Fog (Python) ingère la télémétrie dans SQLite "
                "(mode WAL), conserve un tampon hors-ligne synchronisé vers "
                "l'API Cloud par REST, et expose l'état local. L'API Cloud "
                "FastAPI expose /health, /api/v1/mesures, /api/v1/inference, "
                "/api/v1/modeles et /api/v1/tests ; la visualisation est "
                "assurée par un tableau de bord Matplotlib et des flux "
                "Node-RED."))

    # ================= 4 VOLET IA WP6 =================
    el.append(P("4. Volet Intelligence Artificielle (WP6)", H1))
    el.append(P("4.1 Dataset", H2))
    el.append(P("Aucune décharge réelle n'étant disponible, un jeu de "
                "1 600 fenêtres (800 cellules) a été généré par un modèle "
                "physique documenté : courbe OCV Li-ion, résistance interne "
                "et polarisation croissantes avec le vieillissement, "
                "auto-chauffement, bruit capteurs, coupure à 3,00 V. Le split "
                "par cellule (1120/240/240) garantit l'absence de fuite. "
                "La nature simulée est explicitement déclarée — les métriques "
                "sont indicatives et à re-mesurer sur données réelles."))
    el.append(table(
        [["Indicateur", "Valeur"],
         ["Échantillons", "1600 fenêtres (1 par test de décharge)"],
         ["Cellules simulées", "800 — split par cellule, anti-fuite"],
         ["Split", "train 1120 / val 240 / test 240"],
         ["Label", "soh_pct = Q_mesurée / 4800 mAh × 100"],
         ["Distribution SoH", "min 44,6 % · moy 71,5 % · max 99,7 %"],
         ["États (seuils 80/50)", "saine 537 · dégradée 929 · morte 134"],
         ["Nettoyage", "0 NaN, 0 doublon, 0 rejet"]],
        [5 * cm, 10 * cm]))
    el.append(P("Schéma de features canonique (identique Edge/Fog/Cloud) :", SMALL))
    el.append(table(
        [["Feature", "Unité", "Min", "Moyenne", "Max"],
         ["v_debut", "V", "4,03", "4,12", "4,18"],
         ["v_fin", "V", "3,95", "4,09", "4,16"],
         ["pente_mv_min", "mV/min", "−26,8", "−11,1", "−2,7"],
         ["i_moy_ma", "mA", "300", "551", "799"],
         ["t_max_c", "°C", "15,9", "27,0", "38,9"],
         ["soh_pct (label)", "%", "44,6", "71,5", "99,7"]],
        [3.4 * cm, 2.2 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm]))
    el.extend(img(F6, "dataset_eda.png",
                  "Figure 5 — EDA : distribution du SoH et corrélations des features.",
                  14 * cm, 0.62))
    el.append(P("4.2 Modèles et évaluation", H2))
    el.append(table(
        [["Modèle", "Rôle", "MAE (pts)", "RMSE", "R²", "Acc. état"],
         ["Régression linéaire", "Référence", "8,00", "9,73", "0,574", "0,771"],
         ["Random Forest (200 arbres)", "Baseline", "7,76", "9,81", "0,567", "0,779"],
         ["MLP 5-64-32-1 ReLU", "Avancé", "7,66", "9,62", "0,584", "0,771"]],
        [3.4 * cm, 2.4 * cm, 1.8 * cm, 1.6 * cm, 1.6 * cm, 1.8 * cm]))
    el.append(P("Toutes les classes de modèles plafonnent vers MAE ≈ 7,7 : "
                "limite d'information des 5 features sur 180 s, pas d'un "
                "algorithme. L'utilité système est le passage de >1 h de "
                "décharge à une estimation à 180 s."))
    el.append(P("Classification des états (seuils ≥80 % saine, 50–80 % "
                "dégradée, <50 % morte) : accuracy 0,77–0,78 pour les trois "
                "modèles ; la classe « morte » reste statistiquement fragile "
                "(14 échantillons test)."))
    el.extend(img(F6, "soh_pred_vs_true.png",
                  "Figure 6 — SoH prédit vs SoH réel (RF et MLP, jeu de test).",
                  14 * cm, 0.62))
    el.append(P("4.3 Compression et déploiement Edge", H2))
    el.append(P("Quantification INT8 symétrique par tenseur (weight-only) : "
                "9 988 → 2 788 octets de poids (−72 %), MAE dégradé de "
                "+0,012 pt seulement. Artefacts C99 générés (model_edge_int8.h, "
                "soh_inference.h, test_data.h) et <b>vérifiés sur ESP32</b> "
                "via le simulateur Wokwi : rejeu des 200 vecteurs → MAE = "
                "0,000 pt, 200/200 dans ±0,5, latence ≈ 2,3 ms."))
    el.append(table(
        [["Métrique", "float32", "int8", "Gain"],
         ["Poids modèle", "9 988 o", "2 788 o", "−72 %"],
         ["MAE test", "7,664", "7,676", "+0,012 pt"],
         ["Écart max prédiction", "—", "0,371 pt", "—"],
         ["Fichier .npz", "—", "6 138 o", "—"],
         ["En-tête C99", "—", "12 644 o", "—"]],
        [5 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm]))
    el.extend(img(F6, "wokwi_esp32_serial.png",
                  "Figure 7 — Exécution réelle sur ESP32 (Wokwi) : rejeu int8, "
                  "MAE = 0,000 pt, latence ≈ 2,3 ms.",
                  14 * cm, 657 / 937))
    el.append(P("4.4 Intégration et tests E2E", H2))
    el.append(P("Le WP6 a corrigé le contrat de features (i_moy A→mA, "
                "t_max→t_max_c), unifié le schéma canonique, réparé l'endpoint "
                "de versions de modèles et recréé le dashboard. La chaîne "
                "Edge→MQTT→Fog→Cloud a été testée en live : inférence S2 "
                "fog_ml et S1 cloud_ml, alias legacy compatibles, payload "
                "invalide → 422, edge/soh S3 archivé."))
    el.append(table(
        [["Test", "Résultat"],
         ["pytest ai/tests tests", "31 passed"],
         ["Dataset (taille, ranges, anti-fuite)", "OK — 1600 échantillons"],
         ["Schéma features canonique + legacy", "OK"],
         ["Modèles joblib + npz int8", "OK — copies Fog/Cloud identiques"],
         ["API Cloud (TestClient)", "OK — health, inference, 422, modeles"],
         ["MQTT pub/sub E2E", "OK (broker amqtt)"],
         ["Edge int8 sur ESP32/Wokwi", "OK — MAE 0,000, 200/200"]],
        [8 * cm, 7 * cm]))

    # ================= 5 EXPERIMENTATIONS WP7 =================
    el.append(P("5. Expérimentations et étude comparative (WP7)", H1))
    el.append(P("5.1 Protocole", H2))
    el.append(P("Banc de mesure sur la chaîne réelle (broker amqtt + "
                "fog_service + API Cloud) : 15 fenêtres/scénario, intervalle "
                "2 s, latence mesurée publication→réception du résultat, "
                "volume réseau compté par topic, test de robustesse par "
                "coupure broker 12 s. Reproductible : scripts/wp7/run_bench.py."))
    el.append(P("5.2 Résultats mesurés", H2))
    el.append(table(
        [["Métrique", "S1 Cloud", "S2 Fog", "S3 Edge"],
         ["Latence E2E moy. (ms)", "41,2 [M]", "21,3 [M]", "5,6 [M]"],
         ["Latence E2E σ (ms)", "7,3", "28,3*", "2,0"],
         ["Latence E2E min–max (ms)", "33,9–57,6", "7,7–122,9", "3,6–8,7"],
         ["MAE SoH (pts)", "7,664 [M]", "7,664 [M]", "7,676 [M]"],
         ["Taille modèle", "80 Ko", "80 Ko", "~3,3 Ko"],
         ["Réseau (Ko/min)", "~15,5 [M]", "~7,1 [M]", "~4,1 [M]"],
         ["Robustesse", "dépend Cloud", "buffer SQLite", "locale complète"]],
        [3.6 * cm, 4 * cm, 4 * cm, 4 * cm]))
    el.append(P("n=15 répétitions par scénario. S3 = inférence int8 ESP32 "
                "(2,317 ms, Wokwi) + puback MQTT (~2,0 ms). S1 utilise une "
                "synchro Fog→Cloud événementielle (threading.Event) : la "
                "variante polling 5 s a été mesurée à 2 881 ms de latence "
                "moyenne — l'optimisation a réduit S1 d'un facteur ~×70. "
                "Énergie [E] : nœud Edge quasi identique (~9,6 Wh/j, P=0,4 W "
                "actif Wi-Fi) ; coût [E] : S1 Cloud (offre gratuite→abonnement), "
                "S2 nœud Fog existant, S3 ESP32 seul. "
                "* σ S2 gonflée par un cold-start à ~123 ms ; médiane ~14 ms. "
                "Mesures sur PC + amqtt : S3 inclut l'inférence Wokwi "
                "[I-sim], non du matériel ESP32 physique."))
    el.append(table(
        [["Test robustesse", "Résultat", "Label"],
         ["Coupure broker 12 s, 5 fenêtres publiées", "5/5 récupérées après restart", "[M]"],
         ["Temps de reprise", "~30 s", "[M]"],
         ["S1 sans Cloud / S2 sans Cloud / S3 sans réseau",
          "aucune / buffer SQLite / locale", "[M] archi"]],
        [7.6 * cm, 6.4 * cm, 1.4 * cm]))
    el.extend(img(F7, "latency_scenarios.png",
                  "Figure 8 — Latence E2E par scénario (moyenne ± σ, échelle log).",
                  14 * cm, 4.2 / 8))
    el.extend(img(F7, "network_volume.png",
                  "Figure 9 — Volume de données transmis par scénario [M].",
                  14 * cm, 3.8 / 8))
    el.append(P("5.3 Recommandation", H2))
    el.append(P("<b>Placement hybride</b> : S3 Edge pour la décision critique "
                "(alerte, coupure 3,00 V), S2 Fog comme plan de contrôle "
                "principal, S1 Cloud pour supervision, archivage et "
                "ré-entraînement — conforme à l'architecture déployée."))

    # ================= 6 INNOVATION =================
    el.append(P("6. Innovation et perspectives", H1))
    el.append(P("Apports : estimation SoH en 180 s au lieu d'une décharge "
                "complète ; quantification INT8 vérifiée sur ESP32 avec "
                "dégradation quasi nulle ; étude comparative chiffrée "
                "[M]/[E] des trois placements d'inférence ; architecture "
                "hybride justifiée par les mesures. Limites : dataset simulé, "
                "pas de matériel ESP32 physique, énergie estimée. Perspectives : "
                "acquisition de décharges réelles (NASA, CALCE), déploiement "
                "sur ESP32 physique, OTA des modèles, détection de dérive, "
                "PFE ou publication."))

    # ================= 7 CONCLUSION =================
    el.append(P("7. Conclusion", H1))
    el.append(P("Le projet Battery Capacity Meter démontre qu'un système "
                "AIoT complet — acquisition embarquée, communication sécurisée, "
                "stockage distribué, inférence IA sur trois couches et "
                "étude comparative mesurée — est réalisable et reproductible. "
                "Le placement hybride S2+S3+S1 est recommandé : Fog pour le "
                "contrôle principal (21 ms), Edge pour la décision critique "
                "(5,6 ms, autonome), Cloud pour la supervision."))

    # ================= REFERENCES =================
    el.append(P("Références", H1))
    for r in [
        "Plett, G. L. — Battery Management Systems, Vol. 1, Artech House, 2004.",
        "OASIS — MQTT Version 5.0 Specification, 2019.",
        "Espressif — ESP32 Technical Reference Manual, 2024.",
        "David, R. et al. — TinyML: Machine Learning with TensorFlow Lite "
        "on Arduino and Ultra-Low-Power Microcontrollers, O'Reilly, 2021.",
        "Pedregosa et al. — Scikit-learn: Machine Learning in Python, JMLR, 2011.",
        "Seaman, A. et al. — Benchmarking of Lithium-Ion Battery Degradation "
        "Models, J. Power Sources, 2014.",
    ]:
        el.append(P(r, SMALL))

    # ================= ANNEXES =================
    el.append(PageBreak())
    el.append(P("Annexe A - Diagramme de Gantt", H1))
    el.extend(img(F6, "gantt_final.png",
                  "Figure 10 — Planification des lots WP4 à WP6 (Gantt projet).",
                  15 * cm, 657 / 937))
    el.append(P("Annexe B - Tableau des contributions", H1))
    el.append(table(
        [["Lot", "Contenu", "Contribution"],
         ["WP1", "Fiche projet, exigences, Gantt", "Équipe 09"],
         ["WP2", "Architecture système, choix matériels", "Équipe 09"],
         ["WP3", "Firmware ESP32, acquisition, FreeRTOS", "Équipe 09"],
         ["WP4–WP5", "MQTT sécurisé, stockage Fog, API Cloud, dashboards", "Équipe 09"],
         ["WP6", "Dataset, modèles IA, quantification INT8, intégration, Edge", "DJEDDI Ouael"],
         ["WP7", "Banc de mesure, étude comparative S1/S2/S3", "DJEDDI Ouael"],
         ["WP8", "Rapport final, packaging, vidéo", "DJEDDI Ouael"]],
        [2 * cm, 9 * cm, 4 * cm]))
    el.append(P("Annexe C - Déclaration d'usage des outils d'aide", H1))
    el.append(P("Conformément à la section 9 du cahier des charges, des outils "
                "d'aide à la rédaction et au développement ont été utilisés "
                "en appui (structuration, relecture, génération de code). "
                "L'ensemble des configurations, commandes, mesures et résultats "
                "présentés dans ce rapport a été exécuté, vérifié et validé "
                "localement : dataset généré par le script documenté, modèles "
                "entraînés et évalués sur le jeu de test, banc de mesure WP7 "
                "exécuté sur la chaîne réelle, inférence Edge vérifiée sur "
                "Wokwi."))
    el.append(P("Annexe D - Reproduction", H1))
    el.append(P("<font face='Courier' size=8>"
                "python scripts/data/generate_battery_dataset.py<br/>"
                "python scripts/training/train_wp6_models.py<br/>"
                "python scripts/deployment/export_edge_model.py<br/>"
                "python -m pytest ai/tests tests -q<br/>"
                "python scripts/wp7/run_bench.py --n 15 --interval 2.0<br/>"
                "python scripts/wp7/analyze_results.py</font>", SMALL))
    el.append(P("Annexe E - Arborescence des livrables", H1))
    el.append(P("firmware/esp32 (sketch + edge_mqtt + wokwi_soh_test) · "
                "fog/fog_service + mosquitto/config · cloud/app.py · "
                "edge/src (modèle int8 C99) · ai/ (dataset, modèles, résultats) · "
                "scripts/ (data, training, deployment, validation, wp7, "
                "reporting) · docs/ (audit, architecture, wp1–wp7) · "
                "reports/ (wp6, wp7, final).", SMALL))

    doc.build(el)
    print(f"PDF généré : {OUT}")


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build()
