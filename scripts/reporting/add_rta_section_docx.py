"""Insere la section 7.8 (analyse ordonnancement FreeRTOS / simulateur
M2IA_SEIOT) dans reports/Rapport_Final_Projet_Equipe09_VF.docx,
avant le heading "8. Verification de bout en bout".

Usage : python scripts/reporting/add_rta_section_docx.py
Prerequis : fermer le docx dans Word.
"""
import docx
from docx.shared import Pt

PATH = "reports/Rapport_Final_Projet_Equipe09_VF.docx"
d = docx.Document(PATH)
target = None
for p in d.paragraphs:
    if p.style.name == "Heading 1" and p.text.strip().startswith("8."):
        target = p
        break
assert target, "heading 8 introuvable"
if any("7.8 Analyse" in p.text for p in d.paragraphs):
    print("section 7.8 deja presente - rien a faire")
    raise SystemExit(0)

def ins(txt, style=None, bold=False):
    np = target.insert_paragraph_before("", style=style)
    r = np.add_run(txt)
    r.bold = bold
    return np

ins("7.8 Analyse d'ordonnancement FreeRTOS — simulateur M2IA_SEIOT "
    "(DJEDDI Ouael)", style="Heading 2")
ins("Le firmware ESP32 (/firmware/esp32/sketch.ino) implémente quatre "
    "tâches FreeRTOS temps réel épinglées sur deux cœurs. Leurs paramètres "
    "temporels (période = tick d'acquisition 100 ms pour acq/trait/com, "
    "1 s pour l'affichage OLED ; WCET estimés de façon conservative à "
    "partir des transactions I2C ADS1115/SSD1306 et du formatage JSON) ont "
    "été saisis dans le simulateur d'ordonnancement du module Systèmes "
    "Embarqués (rdjerbi.univ-boumerdes.dz/M2IA_SEIOT), en mode analyse "
    "RM vs EDF avec C_cs = 0,1 ms. Le modèle est volontairement "
    "mono-processeur : il constitue une borne pessimiste du système réel "
    "bi-cœur (cœur 0 : com + affich ; cœur 1 : acq + trait).")

rows = [
    ("Tâche firmware", "Cœur / priorité", "WCET C (ms)", "Période T (ms)",
     "Échéance D (ms)", "U_i"),
    ("acq — acquisition ADS1118/DS18B20", "1 / 4", "5 (est.)", "100", "100", "5,0 %"),
    ("trait — filtrage + machine d'état", "1 / 3", "3 (est.)", "100", "100", "3,0 %"),
    ("com — MQTT/Serial JSON", "0 / 2", "3 (est.)", "100", "100", "3,0 %"),
    ("affich — OLED SSD1306", "0 / 1", "20 (est.)", "1000", "1000", "2,0 %"),
]
t = d.add_table(rows=len(rows), cols=6)
try:
    t.style = d.styles["Table Grid"]
except Exception:
    pass
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = t.rows[i].cells[j]
        c.text = ""
        r = c.paragraphs[0].add_run(val)
        r.font.size = Pt(9)
        if i == 0:
            r.bold = True
target._p.addprevious(t._tbl)

ins("Résultats du simulateur : U_nom = 13,00 % (U_eff = 13,62 % avec "
    "overhead), très inférieur à la borne de Liu & Layland N=4 (75,68 %) "
    "→ ordonnançable garanti sous Rate Monotonic. Sous EDF : 0 échéance "
    "ratée. Analyse RTA exacte : WCRT T1 = 5,10 ms, T2 = 8,30 ms, "
    "T3 = 11,50 ms, T4 = 31,70 ms — toutes ≤ échéances. Les chronogrammes "
    "RM/EDF sont conservés dans ai/results/figures/rta_freertos_edge.png. "
    "Les WCET restent des estimations [E] : la trace réelle du firmware "
    "(commande 't' sur le port série, champs maxAcqUs/maxComUs) permettra "
    "de les remplacer par des mesures [M] sur ESP32 physique.")

d.save(PATH)
print("OK - section 7.8 inseree")
