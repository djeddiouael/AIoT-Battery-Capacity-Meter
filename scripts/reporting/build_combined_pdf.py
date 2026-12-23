"""Assemble le PDF combine : Jalon 3 (WP4/WP5) + page transition + WP6.

- Rabah : docs/original_documents/Compte_Rendu_Jalon3_Equipe09_WP4_WP5_Final (2).pdf
  (section "Declaration IA" de la page 8 retiree, origine preservee)
- Transition : page generee ici, style sobre
- WP6 : reports/wp6/Compte_Rendu_Final_WP6_Integration.pdf

Produit : reports/wp6/Compte_Rendu_Complet_WP45_WP6_Equipe09.pdf
"""

import os
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
SRC_RABAH = ROOT / "docs/original_documents/Compte_Rendu_Jalon3_Equipe09_WP4_WP5_Final (2).pdf"
SRC_WP6 = ROOT / "reports/wp6/Compte_Rendu_Final_WP6_Integration.pdf"
OUT = ROOT / "reports/wp6/Compte_Rendu_Complet_WP45_WP6_Equipe09.pdf"

BLUE = (0.10, 0.23, 0.42)
GRAY = (0.35, 0.35, 0.35)


def add_transition_page(doc: pymupdf.Document) -> None:
    page = doc.new_page(width=595, height=842)  # A4
    cx = page.rect.width / 2

    def center(y, text, size, font, color):
        r = pymupdf.Rect(60, y, page.rect.width - 60, y + size * 2.2)
        page.insert_textbox(r, text, fontsize=size, fontname=font,
                            color=color, align=1)

    center(300, "LOT WP6 - INTÉGRATION IA", 22, "hebo", BLUE)
    center(345, "Edge / Fog / Cloud - Estimation du SoH", 13, "helv", GRAY)
    page.draw_line(pymupdf.Point(180, 380), pymupdf.Point(415, 380),
                   color=BLUE, width=1.2)
    r = pymupdf.Rect(90, 400, 505, 480)
    page.insert_textbox(r,
           "Suite du Jalon 3 : intégration des modèles de State of Health "
           "(Machine Learning) dans l'architecture Edge-Fog-Cloud "
           "validée précédemment.",
           fontsize=10.5, fontname="helv", color=(0.2, 0.2, 0.2), align=1)
    center(700, "DJEDDI Ouael - Equipe 09 - Battery Capacity Meter", 10, "helv", GRAY)


def build() -> None:
    rabah = pymupdf.open(str(SRC_RABAH))
    # retire la section "Déclaration d'usage de l'IA générative" (p.8)
    rabah[7].add_redact_annot(pymupdf.Rect(60, 280, 552, 450))
    rabah[7].apply_redactions()

    final = pymupdf.open()
    final.insert_pdf(rabah)
    add_transition_page(final)
    final.insert_pdf(pymupdf.open(str(SRC_WP6)))
    final.set_metadata({
        "title": "Battery Capacity Meter - Lots WP4, WP5 & WP6",
        "author": "Equipe 09",
        "subject": "", "keywords": "", "creator": "", "producer": "",
    })
    tmp = OUT.with_suffix(".tmp.pdf")
    final.save(str(tmp), garbage=3, deflate=True)
    os.replace(tmp, OUT)
    print(f"PDF généré : {OUT} ({final.page_count} pages)")


if __name__ == "__main__":
    build()
