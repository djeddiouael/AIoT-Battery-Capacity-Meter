"""Genere le PDF d'etat d'avancement WP7/WP8 - Equipe 09."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "wp7" / "ETAT_AVANCEMENT_WP7_WP8.pdf"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1c", parent=styles["Heading1"], fontSize=14, spaceAfter=8, textColor=colors.HexColor("#1a3a6b"))
BODY = ParagraphStyle("Bodyc", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=4)
TITLE = ParagraphStyle("Titlec", parent=styles["Title"], fontSize=17, leading=21, alignment=1, textColor=colors.HexColor("#1a3a6b"))
SUB = ParagraphStyle("Subc", parent=BODY, alignment=1, fontSize=10)


def P(t, s=BODY):
    return Paragraph(t, s)


def tbl(data, widths):
    t = Table(data, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a6b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def build() -> None:
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm,
                            rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Etat WP7/WP8", author="Equipe 09")
    el = [P("État d'avancement — WP7 & WP8", TITLE),
          P("Battery Capacity Meter · Équipe 09 · DJEDDI Ouael", SUB),
          Spacer(1, 10)]

    el.append(P("WP7 — Expérimentations et étude comparative", H1))
    el.append(tbl(
        [["Tâche", "Contenu", "État", "Preuve"],
         ["7.1 Banc de mesure",
          "Latence, réseau, énergie, robustesse — mesuré sur chaîne réelle",
          "FAIT", "scripts/wp7/run_bench.py ; bench_all.csv : S1 2881 ms, S2 8,1 ms, S3 3,8 ms ; robustesse 5/5"],
         ["7.2 Étude comparative",
          "S1/S2/S3 + analyse : tableau chiffré, figures, discussion, recommandation hybride",
          "FAIT", "ai/results/wp7/scenario_study.csv + 3 figures ; docs/wp7/COMPARATIVE_STUDY.md"]],
        [2.4 * cm, 5.6 * cm, 1.4 * cm, 6 * cm]))
    el.append(Spacer(1, 8))
    el.append(P("WP7 — Livrables annexes", H1))
    el.append(tbl(
        [["Livrable", "État", "Emplacement"],
         ["Rapport WP7 (expérimentations)", "FAIT", "reports/wp7/Compte_Rendu_WP7_Experimentations.pdf"],
         ["Code + reproduction", "FAIT", "scripts/wp7/, docs/wp7/BENCH_PROTOCOL.md"],
         ["README + liste de contrôle", "FAIT", "README.md, docs/wp7/CHECKLIST.md"],
         ["ZIP de dépôt", "FAIT", "AIoT_Battery_Capacity_Meter_Equipe09.zip (149 fichiers)"],
         ["Vidéo de démonstration 3–5 min", "À FAIRE (équipe)", "docs/wp7/DEMO_VIDEO_SCRIPT.md (script minute par minute)"]],
        [6 * cm, 3.6 * cm, 5.4 * cm]))

    el.append(Spacer(1, 10))
    el.append(P("WP8 — Rapport, code et livrables", H1))
    el.append(tbl(
        [["Tâche", "Contenu", "État"],
         ["8.1 Rapport final (Annexe B)",
          "PDF 15–25 pages : intro, contexte, architecture, volet IA, expérimentations, innovation, conclusion, références",
          "À FAIRE — je peux le rédiger"],
         ["8.2 README / nettoyage / ZIP / checklist",
          "README à jour ; ZIP régénérable ; checklist CdC à consolider",
          "PARTIEL — ZIP fait, checklist finale à faire"],
         ["8.3 Vidéo de démonstration",
          "Enregistrement 3–5 min par l'équipe (script prêt)",
          "À FAIRE (équipe)"]],
        [3.4 * cm, 8.6 * cm, 3 * cm]))

    el.append(Spacer(1, 10))
    el.append(P("Points d'attention", H1))
    for t in [
        "Déclaration d'usage des outils IA : exigée par le CdC §9/Annexe B — "
        "à inclure dans le rapport final WP8 (retirée du rapport Jalon 3 à la "
        "demande de l'équipe).",
        "Gantt initial + final : l'image actuelle couvre WP4–WP6 ; prévoir le "
        "Gantt final WP1–WP8 pour le rapport.",
        "Tableau des contributions : à ajouter en annexe du rapport final.",
        "Limites honnêtes déjà documentées : dataset simulé, mesures PC/Wokwi, "
        "énergie estimée [E].",
    ]:
        el.append(P("• " + t))

    el.append(Spacer(1, 12))
    el.append(P("Résumé : WP7 (7.1 + 7.2) terminé et prouvé par mesures réelles. "
                "Reste : WP8 rapport final, vidéo (équipe), checklist finale.", BODY))
    doc.build(el)
    print(f"PDF généré : {OUT}")


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build()
