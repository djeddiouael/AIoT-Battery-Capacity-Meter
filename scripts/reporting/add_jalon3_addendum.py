"""Ajoute un addendum "Journal d'execution et artefacts de preuve"
(DJEDDI Ouael) au rapport Jalon 3 final, avant la section Limites.

Insere 2 pages generees (style sobre) dans
reports/Jalon3_G9_2026-12-23.pdf a la position 17 (avant "8. Limites").

Artefacts couverts : tests live Mosquitto 23/23, simulation Edge E2E,
log broker, base Fog, dashboard Matplotlib, compte rendu WP4 PDF,
analyse d'ordonnancement FreeRTOS (simulateur M2IA_SEIOT).
"""
import shutil
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "reports" / "Jalon3_G9_2026-12-23.pdf"
FIG_RTA = ROOT / "ai" / "results" / "figures" / "rta_freertos_edge.png"
FIG_DASH = ROOT / "ai" / "results" / "figures" / "wp5_dashboard_fogdb.png"
BAK = ROOT / "reports" / "Jalon3_G9_2026-12-23_backup.pdf"

BLUE = (0.10, 0.23, 0.42)
DARK = (0.15, 0.15, 0.15)
GRAY = (0.40, 0.40, 0.40)

W, H = 595, 842  # A4
ML, MR, MT = 60, 55, 60
CW = W - ML - MR


def wrap(text, font, size, width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if pymupdf.get_text_length(t, fontname=font, fontsize=size) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(page, x, y, text, font="helv", size=9.5, leading=13,
                 color=DARK, width=CW, max_lines=60):
    for ln in wrap(text, font, size, width)[:max_lines]:
        page.insert_text((x, y), ln, fontname=font, fontsize=size, color=color)
        y += leading
    return y


def heading(page, y, text, size=13):
    page.insert_text((ML, y), text, fontname="hebo", fontsize=size, color=BLUE)
    return y + size + 8


def subheading(page, y, text, size=10.5):
    page.insert_text((ML, y), text, fontname="hebo", fontsize=size, color=DARK)
    return y + size + 6


def table(page, y, headers, rows, col_w, size=8.5, row_h=15):
    x0 = ML
    # entete
    page.draw_rect(pymupdf.Rect(x0, y - size - 2, x0 + sum(col_w), y + 4),
                   color=None, fill=(0.90, 0.93, 0.97))
    cx = x0
    for j, htxt in enumerate(headers):
        page.insert_text((cx + 3, y + 1), htxt, fontname="hebo",
                         fontsize=size, color=BLUE)
        cx += col_w[j]
    y += row_h
    for i, row in enumerate(rows):
        cx = x0
        if i % 2 == 1:
            page.draw_rect(pymupdf.Rect(x0, y - size - 2,
                                        x0 + sum(col_w), y + row_h - 4),
                           color=None, fill=(0.97, 0.97, 0.97))
        for j, val in enumerate(row):
            # retour a la ligne simple si trop long
            txt = str(val)
            while pymupdf.get_text_length(txt, fontname="helv",
                                          fontsize=size) > col_w[j] - 6 \
                    and len(txt) > 8:
                txt = txt[:-2]
                if not txt.endswith("…"):
                    txt += "…"
                break
            page.insert_text((cx + 3, y), txt, fontname="helv",
                             fontsize=size, color=DARK)
            cx += col_w[j]
        y += row_h
    # cadre
    page.draw_rect(pymupdf.Rect(x0, y - (len(rows) + 1) * row_h - 2,
                                x0 + sum(col_w), y - 2), color=GRAY, width=0.5)
    return y + 8


def page1(doc):
    p = doc.new_page(width=W, height=H)
    y = MT
    y = heading(p, y, "Compléments et journal d'exécution — DJEDDI Ouael")
    y = draw_wrapped(
        p, ML, y,
        "Cette section complète le rapport du Jalon 3 par le journal des "
        "exécutions live réalisées après la rédaction initiale : validation "
        "de la sécurité MQTT sur broker Mosquitto réel, relance du simulateur "
        "Edge, régénération du tableau de bord Fog et analyse "
        "d'ordonnancement temps réel du firmware. Tous les artefacts sont "
        "conservés dans le dépôt.", size=9.5, leading=13)
    y += 6
    y = subheading(p, y, "A. Sécurité MQTT — validation live (complément WP4)")
    y = draw_wrapped(
        p, ML, y,
        "Le script scripts/wp4/test_mqtt_security_live.py a été exécuté "
        "contre Mosquitto 2.1.4 (conteneur Docker) : 23/23 tests PASS "
        "(authentification, ACL par livraison effective, TLS 8883). Le "
        "simulateur Edge scripts/validation/simulate_edge_e2e.py a été "
        "relancé contre le broker sécurisé : connexion anonyme rejetée, "
        "edge09 authentifié, 10 télémétries QoS 1, fenêtre 180 s et SoH S3 "
        "publiés et acceptés par le Fog. Le listener TLS 8883 a été activé "
        "(mapping hôte 18883 sous Windows) ; scripts/setup/setup_security.sh "
        "a été corrigé (chemin, régénération passwd, compatibilité Git "
        "Bash/OpenSSL).", size=9, leading=12.5)
    y += 4
    y = table(p, y,
              ["Artefact", "Contenu", "Chemin"],
              [
                  ["Journal des tests broker", "23/23 PASS auth+ACL+TLS",
                   "ai/results/wp4_security_live.txt"],
                  ["Simulation Edge E2E", "Anonyme rejeté, edge09 auth., télémétries+SoH",
                   "ai/results/wp4/simulate_edge_e2e_output.txt"],
                  ["Log Mosquitto", "Connexions MQTT 1883 / MQTTS 8883",
                   "ai/results/wp4/mosquitto_live.log"],
                  ["Base Fog", "20 télémétries, 2 états, 2 fenêtres, 4 SoH",
                   "fog/data/fog_battery.db"],
                  ["Dashboard Fog", "Courbes V/I/T/Q + SoH (20 éch.)",
                   "ai/results/figures/wp5_dashboard_fogdb.png"],
                  ["Compte rendu WP4", "Architecture, ACL, TLS, 23 tests",
                   "reports/wp4/Compte_Rendu_WP4_Securite_MQTT.pdf"],
              ],
              [4.2 * 72 / 2.54, 5.2 * 72 / 2.54, 6.9 * 72 / 2.54],
              size=8, row_h=14)
    return p


def page2(doc):
    p = doc.new_page(width=W, height=H)
    y = MT
    y = subheading(p, y, "B. Analyse d'ordonnancement FreeRTOS "
                         "(simulateur M2IA_SEIOT)", size=11)
    y = draw_wrapped(
        p, ML, y,
        "Le firmware /firmware/esp32/sketch.ino implémente quatre tâches "
        "FreeRTOS épinglées sur deux cœurs. Leurs périodes (tick 100 ms "
        "pour acq/trait/com, 1 s pour l'affichage OLED) et WCET estimés de "
        "façon conservative ont été saisis dans le simulateur du module "
        "Systèmes Embarqués (rdjerbi.univ-boumerdes.dz/M2IA_SEIOT), analyse "
        "RM vs EDF avec C_cs = 0,1 ms. Le modèle mono-processeur est une "
        "borne pessimiste du système bi-cœur réel (cœur 0 : com + affich ; "
        "cœur 1 : acq + trait).", size=9.5, leading=13)
    y += 4
    y = table(p, y,
              ["Tâche", "Cœur/Prio", "WCET (ms)", "T (ms)", "D (ms)", "U_i"],
              [
                  ["acq — ADS1115/DS18B20", "1 / 4", "5 (est.)", "100", "100", "5,0 %"],
                  ["trait — filtrage + état", "1 / 3", "3 (est.)", "100", "100", "3,0 %"],
                  ["com — MQTT/Serial JSON", "0 / 2", "3 (est.)", "100", "100", "3,0 %"],
                  ["affich — OLED SSD1306", "0 / 1", "20 (est.)", "1000", "1000", "2,0 %"],
              ],
              [3.6 * 72 / 2.54, 2.0 * 72 / 2.54, 1.9 * 72 / 2.54,
               1.3 * 72 / 2.54, 1.3 * 72 / 2.54, 1.2 * 72 / 2.54],
              size=8.5, row_h=15)
    y += 6
    y = draw_wrapped(
        p, ML, y,
        "Résultats : U_nom = 13,00 % (U_eff = 13,62 % avec overhead) < borne "
        "Liu & Layland N=4 (75,68 %) → ordonnançable garanti sous Rate "
        "Monotonic ; sous EDF : 0 échéance ratée. RTA exacte : WCRT "
        "T1 = 5,10 ms, T2 = 8,30 ms, T3 = 11,50 ms, T4 = 31,70 ms — toutes "
        "≤ échéances. Chronogrammes : ai/results/figures/"
        "rta_freertos_edge.png. Les WCET restent des estimations [E] : la "
        "trace réelle du firmware (commande 't' série, maxAcqUs/maxComUs) "
        "permettra des mesures [M] sur ESP32 physique. Figures en page "
        "suivante.", size=9.5, leading=13)
    return p


def page_figures(doc):
    p = doc.new_page(width=W, height=H)
    y = MT
    y = heading(p, y, "Figures — preuves visuelles (DJEDDI Ouael)")
    # Figure A : chronogrammes RM vs EDF (ratio 2.21) -> pleine largeur
    if FIG_RTA.exists():
        pix = pymupdf.Pixmap(str(FIG_RTA))
        scale = min(CW / pix.width, 240 / pix.height)
        rect = pymupdf.Rect(ML, y, ML + pix.width * scale,
                            y + pix.height * scale)
        p.insert_image(rect, filename=str(FIG_RTA))
        y = rect.y1 + 8
        p.insert_text((ML, y),
                      "Figure A - Chronogrammes RM vs EDF "
                      "(simulateur M2IA_SEIOT, 4 taches FreeRTOS)",
                      fontname="hebo", fontsize=9, color=GRAY)
        y += 20
    # Figure B : dashboard Fog (ratio 1.22) -> pleine largeur si possible
    if FIG_DASH.exists():
        pix = pymupdf.Pixmap(str(FIG_DASH))
        max_h = H - MT - 70 - y
        scale = min(CW / pix.width, max_h / pix.height)
        rect = pymupdf.Rect(ML, y, ML + pix.width * scale,
                            y + pix.height * scale)
        p.insert_image(rect, filename=str(FIG_DASH))
        p.insert_text((ML, rect.y1 + 8),
                      "Figure B - Tableau de bord Fog regenere "
                      "(fog_battery.db, 20 echantillons)",
                      fontname="hebo", fontsize=9, color=GRAY)
    return p


def main():
    if not PDF.exists():
        raise SystemExit(f"PDF introuvable : {PDF}")
    shutil.copy2(PDF, BAK)
    doc = pymupdf.open(PDF)
    # inserer les 2 pages avant "8. Limites" (page index 17)
    pos = 17
    page1(doc)
    page2(doc)
    page_figures(doc)
    # deplacer les 3 dernieres pages creees a la position pos
    total = doc.page_count
    doc.move_page(total - 3, pos)
    doc.move_page(total - 2, pos + 1)
    doc.move_page(total - 1, pos + 2)
    tmp = PDF.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    shutil.move(tmp, PDF)
    print(f"OK - 2 pages inserees a la position {pos} -> {PDF}")
    print(f"backup : {BAK}")


if __name__ == "__main__":
    main()
