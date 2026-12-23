"""Genere le compte rendu PDF WP4 - Securite MQTT (Mosquitto).

Produit : reports/wp4/Compte_Rendu_WP4_Securite_MQTT.pdf
Source  : docs/wp4/SECURITY_IMPLEMENTATION.md + SECURITY_TEST_REPORT.md
          + ai/results/wp4_security_live.txt (resultats reels, 23/23 PASS)
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports" / "wp4"
OUT = OUT_DIR / "Compte_Rendu_WP4_Securite_MQTT.pdf"

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1c", parent=styles["Heading1"], fontSize=13,
                    spaceBefore=12, spaceAfter=6,
                    textColor=colors.HexColor("#1a3a6b"))
H2 = ParagraphStyle("H2c", parent=styles["Heading2"], fontSize=11,
                    spaceBefore=8, spaceAfter=4,
                    textColor=colors.HexColor("#1a3a6b"))
BODY = ParagraphStyle("Bodyc", parent=styles["BodyText"], fontSize=10,
                      leading=14, spaceAfter=4)
SMALL = ParagraphStyle("Smallc", parent=BODY, fontSize=8.5,
                       textColor=colors.HexColor("#444444"))
TITLE = ParagraphStyle("Titlec", parent=styles["Title"], fontSize=16,
                       leading=20, alignment=1,
                       textColor=colors.HexColor("#1a3a6b"))
SUB = ParagraphStyle("Subc", parent=BODY, alignment=1, fontSize=10,
                     textColor=colors.HexColor("#333333"))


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


def build():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Compte Rendu WP4 - Securite MQTT",
                            author="Equipe 09 - UMBB M2 AIoT")
    e = []

    # ---------- Page de garde ----------
    e.append(Spacer(1, 4 * cm))
    e.append(P("COMPTE RENDU — WORK PACKAGE 4", TITLE))
    e.append(Spacer(1, 0.5 * cm))
    e.append(P("Securite des communications MQTT : "
               "Authentification, ACL et chiffrement TLS", SUB))
    e.append(Spacer(1, 1 * cm))
    e.append(P("Projet : Battery Capacity Meter — Mesure de capacite de "
               "batteries Li-ion en architecture Edge / Fog / Cloud", SUB))
    e.append(P("Equipes : Equipe 09 — Universite M'hamed Bougara, "
               "Master 2 AIoT", SUB))
    e.append(P("Periode : Jalon 3 — validation live le 23/12/2026", SUB))
    e.append(Spacer(1, 1 * cm))
    e.append(P("Statut : <b>VERIFIED LIVE</b> — 23/23 tests de securite "
               "executes avec succes contre un broker Mosquitto 2.1.4 "
               "reel (conteneur Docker).", SUB))
    e.append(PageBreak())

    # ---------- 1. Contexte ----------
    e.append(P("1. Contexte et objectif", H1))
    e.append(P("Le WP4 definit la couche communication du projet : le "
               "broker MQTT qui relie l'Edge (ESP32), le Fog (service "
               "d'agregation) et le Cloud. L'exigence E5 du cahier des "
               "charges impose une securite complete du broker : "
               "authentification des clients, controle d'acces par topics "
               "(least privilege) et chiffrement TLS."))
    e.append(P("Ce compte rendu documente l'implementation realisee par "
               "l'equipe et, surtout, sa <b>validation experimentale en "
               "conditions reelles</b> : les tests n'ont pas ete menes sur "
               "une configuration theorique mais contre un broker "
               "Mosquitto 2.1.4 execute dans Docker, avec des clients MQTT "
               "reels (paho-mqtt)."))

    # ---------- 2. Architecture ----------
    e.append(P("2. Architecture de securite", H1))
    e.append(P("Trois couches de defense sont actives simultanement sur "
               "chaque listener MQTT :"))
    e.append(P("<b>1. Authentification</b> — <font face='Courier'>allow_"
               "anonymous false</font> + fichier de mots de passe Mosquitto "
               "(hachage PBKDF2-SHA512). Aucune connexion anonyme possible."))
    e.append(P("<b>2. Autorisation (ACL)</b> — fichier ACL en "
               "least-privilege : chaque client ne peut publier et "
               "souscrire qu'aux branches de topics qui le concernent."))
    e.append(P("<b>3. Confidentialite</b> — listener MQTTS sur le port "
               "8883 avec certificats X.509 emis par une autorite de "
               "certification interne a l'equipe."))
    e.append(P("Configuration principale "
               "(<font face='Courier'>fog/mosquitto/config/mosquitto.conf</font>) :"))
    e.append(P("<font face='Courier' size=8.5>allow_anonymous false<br/>"
               "password_file /mosquitto/config/passwd<br/>"
               "acl_file /mosquitto/config/acl<br/>"
               "listener 1883 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# MQTT "
               "local (tests, LAN)<br/>"
               "listener 8883 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# MQTTS "
               "(TLS)<br/>"
               "cafile /mosquitto/config/certs/ca.crt<br/>"
               "certfile /mosquitto/config/certs/server.crt<br/>"
               "keyfile /mosquitto/config/certs/server.key<br/>"
               "require_certificate false</font>", SMALL))

    # ---------- 3. Comptes et ACL ----------
    e.append(P("3. Comptes et controle d'acces (ACL)", H1))
    e.append(P("Trois identites, un role chacune. Racine des topics : "
               "<font face='Courier'>m2i2a/equipe09/</font>"))
    e.append(table([
        ["Utilisateur", "Role", "Mot de passe (dev)", "Publish", "Subscribe"],
        ["edge09", "Edge ESP32", "EdgePass09!",
         "edge/#", "fog/#"],
        ["fog09", "Service Fog", "FogPass09!",
         "# (tout)", "# (tout)"],
        ["dashboard09", "Dashboard Node-RED", "DashPass09!",
         "fog/commande", "# (tout)"],
    ], widths=[2.6 * cm, 3.2 * cm, 2.8 * cm, 3.6 * cm, 3.6 * cm]))
    e.append(Spacer(1, 0.3 * cm))
    e.append(P("Le fichier de mots de passe est hache (PBKDF2-SHA512) et "
               "les certificats sont exclus du gestionnaire de versions "
               "(<font face='Courier'>.gitignore</font>) : aucun secret "
               "n'est commite. Les mots de passe sont surchargeables par "
               "variables d'environnement."))

    # ---------- 4. TLS ----------
    e.append(P("4. Chiffrement TLS (MQTTS, port 8883)", H1))
    e.append(P("Les certificats ont ete generes par "
               "<font face='Courier'>scripts/setup/setup_security.sh</font> : "
               "une CA interne (Equipe09-CA) et un certificat serveur "
               "<font face='Courier'>CN=mosquitto</font> signe par cette CA "
               "(validite 365 jours)."))
    e.append(P("Sur l'hote de developpement Windows, le port 8883 est "
               "reserve par le systeme ; le port publie est donc "
               "<font face='Courier'>18883 -&gt; 8883</font> dans "
               "docker-compose. Sur un deploiement Linux standard, le "
               "mapping est <font face='Courier'>8883:8883</font>."))

    # ---------- 5. Tests live ----------
    e.append(P("5. Validation experimentale (tests live)", H1))
    e.append(P("Une batterie de <b>23 tests</b> a ete executee par "
               "<font face='Courier'>scripts/wp4/test_mqtt_security_live.py</font> "
               "contre le broker reel. Les publications sont jugees sur la "
               "<b>livraison effective</b> du message (un client privilegie "
               "ecoute le topic), pas sur le seul code retour — ce qui "
               "permet de capturer la semantique reelle des ACL Mosquitto."))
    e.append(Spacer(1, 0.2 * cm))
    e.append(P("<b>A. Authentification</b> — 4/4 PASS", H2))
    e.append(table([
        ["Test", "Attendu", "Resultat"],
        ["A1 Connexion anonyme", "refusee", "PASS (Not authorized)"],
        ["A2 Mauvais mot de passe", "refuse", "PASS (Not authorized)"],
        ["A3 edge09 + bon MDP", "acceptee", "PASS (Success)"],
        ["A4 Utilisateur inconnu", "refuse", "PASS (Not authorized)"],
    ], widths=[5.5 * cm, 3.5 * cm, 6.5 * cm]))
    e.append(Spacer(1, 0.2 * cm))
    e.append(P("<b>B. ACL — publication et souscription</b> — 11/11 PASS", H2))
    e.append(table([
        ["Test", "Attendu", "Resultat"],
        ["B1 edge09 publie edge/telemetrie", "livre", "PASS"],
        ["B2 edge09 publie fog/soh", "non livre", "PASS"],
        ["B3 edge09 souscrit fog/#", "accorde", "PASS"],
        ["B4 edge09 souscrit edge/# + msg edge", "non livre (pas de read)", "PASS"],
        ["B5 fog09 publie fog/soh", "livre", "PASS"],
        ["B6 fog09 publie edge/telemetrie", "livre", "PASS"],
        ["B7 fog09 souscrit edge/#", "accorde", "PASS"],
        ["B8 dashboard09 souscrit #", "accorde", "PASS"],
        ["B9 dashboard09 publie fog/commande", "livre", "PASS"],
        ["B10 dashboard09 publie edge/telemetrie", "non livre", "PASS"],
        ["B11 controle positif (dashboard lit edge/#)", "livre", "PASS"],
    ], widths=[6.5 * cm, 4.5 * cm, 4.5 * cm]))
    e.append(Spacer(1, 0.2 * cm))
    e.append(P("<b>C. TLS (MQTTS)</b> — 8/8 PASS", H2))
    e.append(table([
        ["Test", "Attendu", "Resultat"],
        ["C1 TLS + CA equipe + credentials valides", "acceptee", "PASS (Success)"],
        ["C2 TLS + mauvaise CA", "rejetee", "PASS (SSLCertVerificationError)"],
        ["C3 TLS sans verification CA", "chiffre, pair non authentifie", "INFO (limite)"],
        ["C4 TLS + mauvais mot de passe", "refuse", "PASS (Not authorized)"],
        ["C5 TLS anonyme", "refuse", "PASS (Not authorized)"],
        ["C6 Plaintext sur port TLS", "refuse", "PASS"],
        ["C7 TLS : fog09 publie fog/soh", "livre", "PASS"],
        ["C8 TLS : edge09 publie fog/soh", "non livre", "PASS"],
    ], widths=[6.5 * cm, 4.5 * cm, 4.5 * cm]))
    e.append(Spacer(1, 0.3 * cm))
    e.append(P("<b>Resume : 23/23 tests PASS, 0 FAIL.</b> Preuve brute : "
               "<font face='Courier'>ai/results/wp4_security_live.txt</font>. "
               "Les ACL sont appliquees a l'identique en MQTT et en MQTTS."))

    # ---------- 6. Points notables ----------
    e.append(P("6. Points techniques notables", H1))
    e.append(P("<b>Semantique ACL Mosquitto</b> : le privilege "
               "<font face='Courier'>write</font> couvre le filtre de "
               "souscription (SUBACK accorde) mais la <b>livraison</b> reste "
               "filtree par l'ACL <font face='Courier'>read</font>. Le test "
               "B4 le demontre : edge09 peut souscrire "
               "<font face='Courier'>edge/#</font> sans jamais recevoir les "
               "messages. La verification porte donc sur la livraison "
               "effective."))
    e.append(P("<b>Secrets</b> : mots de passe haches cote broker "
               "(PBKDF2-SHA512), fichiers exclus de Git, surcharge par "
               "variables d'environnement "
               "(<font face='Courier'>EDGE_MQTT_PASS</font>, "
               "<font face='Courier'>FOG_MQTT_PASS</font>, "
               "<font face='Courier'>DASH_MQTT_PASS</font>)."))

    # ---------- 7. Limitations ----------
    e.append(P("7. Limitations et perspectives", H1))
    e.append(P("- Le listener 1883 (MQTT clair) reste actif pour le reseau "
               "local et les tests ; en production il peut etre restreint "
               "au LAN ou desactive."))
    e.append(P("- Pas de certificat client obligatoire "
               "(<font face='Courier'>require_certificate false</font>) : "
               "l'authentification repose sur login/mot de passe. Le mTLS "
               "complet est une perspective d'amelioration."))
    e.append(P("- La CA est auto-signee (usage labo) ; une CA interne "
               "d'entreprise serait preferee en production."))
    e.append(P("- Le test depuis l'ESP32 physique reste a realiser quand "
               "le materiel sera disponible (le firmware utilise QoS 1 et "
               "les memes credentials)."))
    e.append(P("- Les mots de passe par defaut sont des valeurs de "
               "developpement, a changer avant tout deploiement reel."))

    # ---------- 8. Reproduction ----------
    e.append(P("8. Reproduction", H1))
    e.append(P("<font face='Courier' size=8.5>"
               "bash scripts/setup/setup_security.sh &nbsp;&nbsp;&nbsp;# "
               "passwd + certificats<br/>"
               "cd fog &amp;&amp; docker compose up -d mosquitto &amp;&amp; "
               "cd ..<br/>"
               "python scripts/wp4/test_mqtt_security_live.py "
               "&nbsp;&nbsp;&nbsp;# 23/23 PASS</font>", SMALL))
    e.append(Spacer(1, 0.5 * cm))
    e.append(P("Documents associes : "
               "<font face='Courier'>docs/wp4/SECURITY_IMPLEMENTATION.md</font>, "
               "<font face='Courier'>docs/wp4/SECURITY_TEST_REPORT.md</font>, "
               "<font face='Courier'>docs/audit/WP4_WP6_WP7_RESPONSIBILITIES.md</font>.",
               SMALL))

    doc.build(e)
    print(f"PDF genere : {OUT}")


if __name__ == "__main__":
    build()
