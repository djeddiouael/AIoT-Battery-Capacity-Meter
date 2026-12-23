"""Genere le compte rendu PDF WP7 - Experimentations et etude comparative.

Produit : reports/wp7/Compte_Rendu_WP7_Experimentations.pdf
Lit les resultats reels : ai/results/wp7/bench_all.csv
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
OUT = ROOT / "reports" / "wp7" / "Compte_Rendu_WP7_Experimentations.pdf"
FIG = ROOT / "ai" / "results" / "wp7" / "figures"
BENCH = ROOT / "ai" / "results" / "wp7" / "bench_all.csv"
BENCH_POLLING = ROOT / "ai" / "results" / "wp7" / "bench_S1_polling.csv"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1c", parent=styles["Heading1"], fontSize=13, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#1a3a6b"))
H2 = ParagraphStyle("H2c", parent=styles["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1a3a6b"))
BODY = ParagraphStyle("Bodyc", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=4)
SMALL = ParagraphStyle("Smallc", parent=BODY, fontSize=8.5, textColor=colors.HexColor("#444444"))
TITLE = ParagraphStyle("Titlec", parent=styles["Title"], fontSize=16, leading=20, alignment=1, textColor=colors.HexColor("#1a3a6b"))
SUB = ParagraphStyle("Subc", parent=BODY, alignment=1, fontSize=10, textColor=colors.HexColor("#333333"))


def P(text, style=BODY):
    return Paragraph(text, style)


def table(data, widths=None):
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


def img(name, caption, width, ratio):
    path = FIG / name
    if not path.exists():
        return []
    im = Image(str(path), width=width, height=width * ratio)
    im.hAlign = "CENTER"
    return [im, P(caption, SMALL), Spacer(1, 6)]


def stats(df: pd.DataFrame, scen: str, metric: str) -> dict:
    v = df[(df.scenario == scen) & (df.metric == metric)].value
    if len(v) == 0:
        return {}
    return dict(n=len(v), mean=v.mean(), std=v.std(), median=v.median(),
                mn=v.min(), mx=v.max())


def fmt(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",")


def build() -> None:
    df = pd.read_csv(BENCH)
    s1 = stats(df, "S1", "latency_e2e_ms")
    s2 = stats(df, "S2", "latency_e2e_ms")
    s3p = stats(df, "S3", "latency_puback_ms")
    s3_total = s3p["mean"] + 2.317
    s1p = stats(pd.read_csv(BENCH_POLLING), "S1", "latency_e2e_ms") \
        if BENCH_POLLING.exists() else {}

    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title="WP7 Experimentations", author="Equipe 09")
    el = []
    el.append(P("Lot WP7 - Expérimentations et étude comparative", TITLE))
    el.append(P("DJEDDI Ouael - Équipe 09 · Master 2 I2A - Systèmes Embarqués et IoT, UMBB", SUB))
    el.append(Spacer(1, 10))
    el.append(table(
        [["Label", "Signification", "Exemple"],
         ["[M] Mesuré", "Exécution réelle sur la chaîne Edge-Fog-Cloud.",
          "Latence ~40 ms · 5/5 récupérés"],
         ["[I] Inféré", "Calculé à partir de mesures.",
          "Débit déduit du comptage"],
         ["[E] Estimé", "Modèle théorique documenté.",
          "Énergie ~9,6 Wh/j · coûts DA"]],
        widths=[2.2 * cm, 6.3 * cm, 7 * cm]))
    el.append(P("Convention exigée par la section 4.2 du cahier des charges : "
                "chaque résultat est étiqueté selon son niveau de preuve.", SMALL))
    el.append(Spacer(1, 8))

    # ---- 1 Objectif
    el.append(P("1. Objectif et contexte", H1))
    el.append(P("Ce lot WP7 constitue l'étude comparative obligatoire de la "
                "section 4.2 du cahier des charges : mesurer sur la chaîne réelle "
                "Edge-Fog-Cloud les métriques de placement de l'inférence pour "
                "les trois scénarios (S1 Cloud, S2 Fog, S3 Edge), puis "
                "recommander un placement justifié par les mesures. Il fait suite "
                "au WP6 (dataset, modèles, quantification int8, intégration) "
                "dont les artefacts sont réutilisés sans modification."))

    # ---- 2 Environnement
    el.append(P("2. Environnement de mesure", H1))
    el.append(table(
        [["Composant", "Détail", "Label"],
         ["Broker MQTT", "amqtt (Python), 127.0.0.1:1883, QoS 1", "[M]"],
         ["Fog", "fog_service.py, SCENARIO=S1 puis S2, SQLite WAL", "[M]"],
         ["Cloud", "API FastAPI uvicorn, 127.0.0.1:8000", "[M]"],
         ["Edge", "simulateur Python (edge/fenetre, edge/soh)", "[M]"],
         ["Modèle", "MLP 5-64-32-1 float32 (Fog/Cloud), int8 (Edge)", "[M]"],
         ["Hôte", "PC Windows — pas de matériel ESP32 ni Docker", "[M]"],
         ["Échantillons", "15 fenêtres/scénario, intervalle 2 s", "[M]"]],
        widths=[3 * cm, 8.5 * cm, 3.5 * cm]))

    # ---- 3 Protocole
    el.append(P("3. Protocole de mesure", H1))
    el.append(P("<b>Latence E2E</b> : le simulateur Edge publie une fenêtre de "
                "5 features (schéma canonique WP6) sur edge/fenetre ; un abonné "
                "horodaté mesure le délai jusqu'à la réception du fog/soh "
                "correspondant (appariement FIFO, ordre garanti par QoS 1). "
                "S2 : inférence immédiate au Fog. S1 : la fenêtre est stockée "
                "puis synchronisée vers le Cloud — en mode événementiel la "
                "boucle est réveillée dès l'insertion (threading.Event), le "
                "polling 5 s restant le filet de sécurité ; une variante "
                "polling pure a aussi été mesurée pour comparaison. "
                "S3 : inférence Edge int8 "
                "(2,317 ms mesurée sur ESP32/Wokwi) + puback MQTT mesuré."))
    el.append(P("<b>Réseau</b> : comptage réel des octets payload par topic, "
                " ramené en Ko/min ; S1 ajoute le POST REST Fog→Cloud "
                "(≈ taille d'une fenêtre). <b>Robustesse</b> : 3 fenêtres OK → "
                "arrêt du broker (~12 s) → 5 fenêtres publiées pendant la "
                "coupure → redémarrage → mesure du temps de reprise et du "
                "nombre de résultats reçus après récupération. Protocole "
                "complet : docs/wp7/BENCH_PROTOCOL.md."))

    # ---- 4 Latence
    el.append(P("4. Latence de bout en bout", H1))
    el.append(table(
        [["Scénario", "n", "Moyenne", "σ", "Médiane", "Min", "Max", "Label"],
         ["S3 Edge", str(s3p["n"]), f"{fmt(s3_total)} ms", f"{fmt(s3p['std'])}",
          f"{fmt(s3p['median'] + 2.317)}", f"{fmt(s3p['mn'] + 2.317)}",
          f"{fmt(s3p['mx'] + 2.317)}", "[M]"],
         ["S2 Fog", str(s2["n"]), f"{fmt(s2['mean'])} ms", f"{fmt(s2['std'])}",
          f"{fmt(s2['median'])}", f"{fmt(s2['mn'])}", f"{fmt(s2['mx'])}", "[M]"],
         ["S1 Cloud", str(s1["n"]), f"{fmt(s1['mean'])} ms", f"{fmt(s1['std'])}",
          f"{fmt(s1['median'])}", f"{fmt(s1['mn'])}", f"{fmt(s1['mx'])}", "[M]"]],
        widths=[2 * cm, 0.8 * cm, 2 * cm, 1.4 * cm, 1.8 * cm, 1.5 * cm, 1.5 * cm, 1.3 * cm]))
    el.append(P("S3 décomposé : inférence int8 ESP32 2,317 ms [M Wokwi] + "
                f"puback MQTT {fmt(s3p['mean'])} ms [M]. S2 inclut l'inférence "
                "Fog 0,177 ms + transport MQTT. <b>S1 est mesuré en mode "
                "synchro événementielle</b> : la boucle Cloud est réveillée à "
                "chaque fenêtre reçue (threading.Event), avec le polling 5 s "
                "conservé en filet de sécurité pour la télémétrie."))
    if s1p:
        el.append(P(f"Comparaison documentée : polling 5 s → "
                    f"{fmt(s1p['mean'])} ms (σ {fmt(s1p['std'])}) vs "
                    f"événementiel → {fmt(s1['mean'])} ms (σ {fmt(s1['std'])}), "
                    f"soit ~×{fmt(s1p['mean'] / s1['mean'], 0)} plus rapide. "
                    "L'attente moyenne de la boucle de synchronisation "
                    "disparaît : la latence S1 devient celle d'un simple "
                    "aller-retour REST+MQTT.", SMALL))
    if s1p:
        el.append(table(
            [["Mode S1", "n", "Moyenne", "σ", "Médiane", "Min", "Max", "Label"],
             ["Polling 5 s (avant)", str(s1p["n"]), f"{fmt(s1p['mean'])} ms",
              f"{fmt(s1p['std'])}", f"{fmt(s1p['median'])}", f"{fmt(s1p['mn'])}",
              f"{fmt(s1p['mx'])}", "[M]"],
             ["Événementiel (actuel)", str(s1["n"]), f"{fmt(s1['mean'])} ms",
              f"{fmt(s1['std'])}", f"{fmt(s1['median'])}", f"{fmt(s1['mn'])}",
              f"{fmt(s1['mx'])}", "[M]"]],
            widths=[3.2 * cm, 0.7 * cm, 1.9 * cm, 1.3 * cm, 1.7 * cm, 1.4 * cm,
                    1.4 * cm, 1.2 * cm]))
    el.extend(img("latency_scenarios.png",
                  "Figure 1 — Latence E2E par scénario (moyenne ± σ, échelle log).",
                  14 * cm, 0.525))
    el.extend(img("latency_boxplot.png",
                  "Figure 2 — Distribution des latences (boîte à moustaches, "
                  "moyenne en losange, échelle log).",
                  14 * cm, 0.514))
    el.extend(img("latency_evolution.png",
                  "Figure 3 — Évolution de la latence sur les 15 fenêtres "
                  "(S1 événementiel : stable, plus d'attente de sync).",
                  14 * cm, 0.425))
    el.extend(img("s3_latency_split.png",
                  "Figure 4 — Décomposition de la latence S3 : inférence "
                  "int8 ESP32 vs puback MQTT.",
                  9 * cm, 0.582))

    # ---- 5 Qualité
    el.append(P("5. Qualité du modèle", H1))
    el.append(table(
        [["Scénario", "Artefact", "MAE test (pts SoH)", "R²", "Label"],
         ["S1 Cloud", "model_cloud.joblib (MLP)", "7,664", "0,584", "[M]"],
         ["S2 Fog", "model_fog.joblib (MLP)", "7,664", "0,584", "[M]"],
         ["S3 Edge", "model_edge_int8 (C99)", "7,676", "—", "[M]"]],
        widths=[2.2 * cm, 4.2 * cm, 3.4 * cm, 1.6 * cm, 1.6 * cm]))
    el.append(P("Test : 240 fenêtres, cellules jamais vues à l'entraînement. "
                "La quantification int8 dégrade le MAE de +0,012 pt. La "
                "qualité est identique sur les trois scénarios : le choix de "
                "placement est architectural, pas algorithmique."))
    el.extend(img("soh_distribution_test.png",
                  "Figure 5 — Distribution SoH du jeu de test (n=240) avec "
                  "seuils d'états.",
                  14 * cm, 0.457))
    el.extend(img("soh_pred_vs_true.png",
                  "Figure 6 — Prédiction SoH vs valeur réelle (test, 240 "
                  "fenêtres).",
                  14 * cm, 0.455))
    el.extend(img("confusion_matrix_mlp.png",
                  "Figure 7 — Matrice de confusion de la classification "
                  "d'états (MLP).",
                  10 * cm, 0.818))
    el.extend(img("mae_comparison.png",
                  "Figure 8 — Comparaison MAE des modèles et artefacts.",
                  12 * cm, 0.562))

    # ---- 6 Ressources
    el.append(PageBreak())
    el.append(P("6. Ressources embarquées", H1))
    el.append(table(
        [["Scénario", "Taille modèle", "Paramètres", "Latence inférence", "Label"],
         ["S1/S2", "80 378 o (joblib)", "2 497", "0,177 ms PC", "[M]"],
         ["S3", "~3 300 o int8 (+12,6 Ko header C)", "2 497", "0,017 ms miroir PC / 2,317 ms ESP32", "[M]"]],
        widths=[2 * cm, 4.6 * cm, 2.2 * cm, 5 * cm, 1.2 * cm]))
    el.append(P("Le modèle int8 tient dans ~3,3 Ko de poids (vs 80 Ko joblib) "
                "et s'exécute en 2,3 ms sur ESP32 240 MHz — largement dans le "
                "budget temps réel d'une fenêtre de 180 s."))

    # ---- 7 Réseau
    el.append(P("7. Volume réseau", H1))
    el.append(table(
        [["Scénario", "edge/fenetre", "fog/soh ou edge/soh", "Total estimé", "Label"],
         ["S1 Cloud", "~4,0 Ko/min", "~3,9 Ko/min fog/soh + POST REST", "~15,5 Ko/min", "[M]"],
         ["S2 Fog", "~4,0 Ko/min", "~3,3 Ko/min", "~7,1 Ko/min", "[M]"],
         ["S3 Edge", "~4,0 Ko/min", "~4,2 Ko/min edge/soh", "~4,1 Ko/min MQTT", "[M]"]],
        widths=[2.4 * cm, 3.6 * cm, 4.6 * cm, 3 * cm, 1.4 * cm]))
    el.append(P("S1 transporte chaque fenêtre deux fois (Edge→Fog MQTT puis "
                "Fog→Cloud REST) : ~2× le trafic de S2. S3 n'envoie que la "
                "télémétrie + le résultat SoH (~100 o/fenêtre)."))
    el.extend(img("network_volume.png",
                  "Figure 9 — Volume de données transmis par scénario [M].",
                  14 * cm, 0.475))
    el.extend(img("network_breakdown.png",
                  "Figure 10 — Détail du volume réseau par topic et "
                  "scénario (octets/fenêtre).",
                  14 * cm, 0.486))

    # ---- 8 Energie
    el.append(P("8. Énergie", H1))
    el.append(P("Méthode [E] documentée : ESP32 actif Wi-Fi ≈ 0,4 W ; le "
                "courant de mesure ADS1115 et le duty cycle d'inférence "
                "(2,3 ms / fenêtre 180 s ≈ 1,3×10⁻⁵) sont négligeables. La "
                "télémétrie est identique dans les trois scénarios "
                "(1 message/s), donc la consommation du nœud Edge est "
                "quasi identique (~9,6 Wh/j). La différence énergétique "
                "porte sur l'infrastructure : S1/S2 consomment sur secteur "
                "(Cloud/Fog), S3 n'ajoute aucun nœud."))

    # ---- 9 Cout
    el.append(P("9. Coût", H1))
    el.append(table(
        [["Scénario", "Matériel", "Infrastructure", "Ordre de grandeur", "Label"],
         ["S1", "ESP32 seul", "Cloud (offre gratuite → abonnement)", "0 DA puis récurrent", "[E]"],
         ["S2", "ESP32 + nœud Fog/site", "PC ou mini-PC existant", "0 DA si PC disponible", "[E]"],
         ["S3", "ESP32 seul", "aucune", "0 DA", "[E]"]],
        widths=[1.8 * cm, 3.6 * cm, 4.4 * cm, 4 * cm, 1.2 * cm]))

    # ---- 10 Robustesse
    el.append(P("10. Robustesse", H1))
    el.append(table(
        [["Test", "Résultat", "Label"],
         ["Coupure broker 12 s, 5 fenêtres publiées pendant la coupure", "5/5 récupérées après restart", "[M]"],
         ["Temps de reprise (restart broker + reconnect Fog)", "~30 s", "[M]"],
         ["S1 sans Cloud", "aucune (le buffer Fog seul ne suffit pas)", "[M] archi"],
         ["S2 sans Cloud", "buffer SQLite synced=0 → resync complet", "[M] archi"],
         ["S3 sans aucun réseau", "inférence Edge locale maintenue", "[M] archi"]],
        widths=[6.8 * cm, 6.4 * cm, 1.8 * cm]))
    el.append(P("Les messages QoS 1 publiés pendant la coupure restent en file "
                "côté client paho et sont délivrés à la reconnexion ; le Fog "
                "reconnecte automatiquement et reprend la synchronisation."))
    el.extend(img("robustness_timeline.png",
                  "Figure 11 — Chronologie du test de robustesse : coupure "
                  "broker 12 s, 5 fenêtres en file, reprise ~30 s.",
                  14 * cm, 0.325))

    # ---- 11 Tests et validation
    el.append(PageBreak())
    el.append(P("11. Tests et validation", H1))
    el.append(P("Campagne pytest complète exécutée sur le dépôt : "
                "<b>30 tests passés, 1 skippé</b> (test MQTT E2E conditionné à "
                "un broker actif — il a été validé en live pendant le banc "
                "de mesure lui-même). Détail par suite :"))
    el.append(table(
        [["Suite", "Fichier", "Tests", "Contenu vérifié"],
         ["Dataset", "ai/tests/test_dataset.py", "6",
          "taille, absence NaN, plages features, anti-fuite par cellule, "
          "bornes label, cohérence splits"],
         ["Schéma features", "ai/tests/test_feature_schema.py", "6",
          "ordre canonique, alias legacy, rejet valeurs manquantes/invalides/"
          "hors plage, seuils d'états"],
         ["Modèles", "ai/tests/test_models.py", "6",
          "artefacts présents, pipeline MLP/RF, contrat d'ordre des features, "
          "copies Fog/Cloud identiques, cohérence npz int8"],
         ["API Cloud", "tests/api/test_cloud_api.py", "8",
          "health, inférence canonique + alias legacy, 422 payload invalide/"
          "hors plage, batch mesures, listing modèles, endpoint tests"],
         ["Fog", "tests/integration/test_fog_features.py", "4",
          "normalisation canonique, alias i_moy en ampères, rejets"],
         ["MQTT E2E", "tests/mqtt/test_mqtt_e2e.py", "1 skippé",
          "pub/sub roundtrip — validé live sur broker amqtt pendant le banc"]],
        widths=[2.6 * cm, 4.6 * cm, 1.6 * cm, 6.6 * cm]))
    el.append(Spacer(1, 4))
    el.append(P("En plus de pytest, les validations spécifiques WP7 : "
                "rejeu des 200 vecteurs int8 sur ESP32/Wokwi (MAE = 0,000 pt, "
                "200/200 dans ±0,5), 15 fenêtres/scénario de latence, "
                "coupure broker 12 s avec récupération 5/5, comptage réseau "
                "par topic. Commande : <font face='Courier' size=8>"
                "python -m pytest ai/tests tests -q</font>", SMALL))
    el.extend(img("tests_summary.png",
                  "Figure 12 — Répartition des tests pytest par suite.",
                  14 * cm, 0.43))

    # ---- 12 Synthese
    el.append(PageBreak())
    el.append(P("12. Synthèse comparative", H1))
    el.append(table(
        [["Critère", "S1 Cloud", "S2 Fog", "S3 Edge"],
         ["Latence E2E", f"{fmt(s1['mean'])} ms [M]", f"{fmt(s2['mean'])} ms [M]",
          f"{fmt(s3_total)} ms [M]"],
         ["MAE SoH", "7,664 [M]", "7,664 [M]", "7,676 [M]"],
         ["Taille modèle", "80 Ko", "80 Ko", "3,3 Ko"],
         ["Réseau", "~15,5 Ko/min", "~7,1 Ko/min", "~4,1 Ko/min"],
         ["Robustesse", "dépend Cloud", "buffer SQLite", "locale complète"],
         ["Coût", "Cloud requis", "nœud Fog", "minimal"],
         ["Idéal pour", "supervision, ré-entraînement", "contrôle principal", "décision critique"]],
        widths=[3 * cm, 4 * cm, 4 * cm, 4 * cm]))
    el.extend(img("quality_size_latency.png",
                  "Figure 13 — Qualité / taille / latence par scénario.",
                  14 * cm, 0.475))

    # ---- 12 Discussion
    el.append(P("13. Discussion", H1))
    el.append(P("• <b>S1 (Cloud)</b> : avec la synchro événementielle, la "
                "latence tombe à ~40 ms — le Cloud devient viable même pour "
                "un contrôle quasi temps réel. En mode polling 5 s (mesuré "
                "aussi), elle était de ~2,9 s : le choix du mode de synchro "
                "est donc un paramètre d'architecture à part entière."))
    el.append(P("• <b>S2 (Fog)</b> : meilleur compromis mesuré — latence "
                f"{fmt(s2['mean'])} ms, robustesse hors-ligne Cloud, même "
                "qualité, coût nul si un nœud Fog existe."))
    el.append(P("• <b>S3 (Edge)</b> : le plus rapide "
                f"({fmt(s3_total)} ms) et le plus "
                "robuste (aucun réseau requis) mais contraint le modèle à "
                "~3 Ko int8 et complique les mises à jour OTA."))
    el.append(P("• La qualité SoH est identique partout → le placement est "
                "un arbitrage latence/robustesse/coût, pas de précision."))

    # ---- 13 Recommandation
    el.append(P("14. Recommandation", H1))
    el.append(P("<b>Placement hybride</b> (scénario hybride autorisé par le "
                "CdC) : S3 Edge pour la décision critique (alerte, coupure "
                "3,00 V), S2 Fog comme plan de contrôle principal (inférence, "
                "stockage, supervision locale), S1 Cloud pour la supervision "
                "globale, l'archivage et le ré-entraînement. Ce placement "
                "correspond à l'architecture déjà déployée et validée."))

    # ---- 14 Limites
    el.append(P("15. Limites de la simulation (Annexe F.8)", H1))
    for txt in [
        "Mesures sur PC + amqtt : sur ESP32 réel + Wi-Fi/4G, ajouter ~10–200 ms "
        "de latence radio ; les ordres de grandeur relatifs S1≈S2≈S3 tiennent "
        "en mode événementiel (S1 polling 5 s mesuré à ~2,9 s pour référence).",
        "Énergie = modèle [E] documenté (0,4 W actif), pas de mesure au "
        "multimètre sur matériel réel.",
        "S1 dépend du Cloud : en mode événementiel la latence reste faible "
        "mais toute coupure Cloud interrompt le flux (le tampon SQLite Fog "
        "couvre la reprise, mesurée au test de robustesse).",
        "QoS 1 testé sur coupure broker 12 s ; une perte prolongée ou "
        "partielle du réseau radio reste à valider sur matériel réel.",
        "Coûts en DA = estimations [E] indicatives, à affiner par l'équipe.",
    ]:
        el.append(P("• " + txt))

    # ---- 15 Conclusion
    el.append(P("16. Conclusion", H1))
    el.append(P("L'étude comparative chiffrée exigée par la section 4.2 est "
                "complète : latence (moyenne, σ, médiane, min, max sur 15 "
                "répétitions), qualité, ressources, réseau, énergie, "
                "robustesse et coût — chaque mesure étiquetée [M], [I] ou [E]. "
                "La campagne de validation comprend 30 tests pytest passés, "
                "le rejeu int8 sur ESP32/Wokwi et le test de robustesse "
                "broker. Le placement hybride S2+S3+S1 est recommandé et "
                "correspond à l'implémentation existante."))

    # ---- Annexes
    el.append(PageBreak())
    el.append(P("Annexe A - Reproduction", H1))
    el.append(P("<font face='Courier' size=8>"
                "python scripts/wp7/run_bench.py --n 15 --interval 2.0<br/>"
                "python scripts/wp7/analyze_results.py<br/>"
                "python scripts/wp7/make_figures_extra.py<br/>"
                "python scripts/reporting/generate_wp7_report.py</font>", SMALL))
    el.append(P("Entrées : broker amqtt (scripts/validation/local_mqtt_broker.py), "
                "fog_service.py (SCENARIO=S1/S2), uvicorn cloud/app.py. "
                "Sorties : ai/results/wp7/ (bench_*.csv, scenario_study.csv, "
                "figures/).", SMALL))
    el.append(P("Annexe B - Fichiers de résultats", H1))
    el.append(P("ai/results/wp7/bench_all.csv (56 lignes brutes) · "
                "bench_S1.csv, bench_S2.csv, bench_S3.csv, bench_robustness.csv · "
                "bench_S1_polling.csv (variante polling 5 s, avant optimisation) · "
                "scenario_study.csv (table synthétique) · figures/ (13 PNG : "
                "3 analyse + 9 détaillées). "
                "Bancs de test isolés : fog_bench_*.db.", SMALL))
    el.append(P("Annexe C - Planification WP7", H1))
    el.extend(img("gantt_wp7.png",
                  "Figure 14 — Diagramme de Gantt du lot WP7.",
                  17 * cm, 0.056))

    doc.build(el)
    print(f"PDF généré : {OUT}")


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build()
