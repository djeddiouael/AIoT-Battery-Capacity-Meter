"""Insere les figures de la section 7.8 (ordonnancement FreeRTOS)
dans reports/Rapport_Final_Projet_Equipe09_VF.docx, apres le
paragraphe "Resultats du simulateur".

Figures : rta_freertos_edge.png (chronogrammes RM/EDF) et
wp5_dashboard_fogdb.png (tableau de bord Fog), avec legendes.
Idempotent : ne reinsere pas si la legende existe deja.
"""
from pathlib import Path

import docx
from docx.oxml import OxmlElement
from docx.shared import Cm
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[2]
DOCX = ROOT / "reports" / "Rapport_Final_Projet_Equipe09_VF.docx"
FIG_RTA = ROOT / "ai" / "results" / "figures" / "rta_freertos_edge.png"
FIG_DASH = ROOT / "ai" / "results" / "figures" / "wp5_dashboard_fogdb.png"

FIGURES = [
    (FIG_RTA, Cm(16),
     "Figure 7.8a : Chronogrammes RM vs EDF du simulateur M2IA_SEIOT "
     "(4 taches FreeRTOS du firmware)."),
    (FIG_DASH, Cm(14),
     "Figure 7.8b : Tableau de bord Fog regenere depuis fog_battery.db "
     "(20 echantillons)."),
]


def new_paragraph_after(paragraph):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    return Paragraph(new_p, paragraph.part)


def main():
    doc = docx.Document(str(DOCX))
    full = "\n".join(p.text for p in doc.paragraphs)
    if "Figure 7.8a" in full:
        print("Figures deja presentes - abandon")
        return

    anchor = None
    for p in doc.paragraphs:
        if p.text.startswith("Résultats du simulateur"):
            anchor = p
            break
    if anchor is None:
        raise SystemExit("Paragraphe 'Resultats du simulateur' introuvable")

    cur = anchor
    for img, width, caption in FIGURES:
        p_img = new_paragraph_after(cur)
        run = p_img.add_run()
        run.add_picture(str(img), width=width)
        p_cap = new_paragraph_after(p_img)
        p_cap.add_run(caption)
        try:
            p_cap.style = doc.styles["Image Caption"]
        except KeyError:
            pass
        cur = p_cap

    doc.save(str(DOCX))
    print("OK - 2 figures inserees dans la section 7.8")


if __name__ == "__main__":
    main()
