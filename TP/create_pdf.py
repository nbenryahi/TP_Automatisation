#!/usr/bin/env python3
"""
Générateur de PDF professionnel pour le compte rendu :
TP Automatisation et enrichissement des alertes Wazuh
Auteur : Benryahi Nouhaida - EST Tétouan
"""

from pathlib import Path
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    KeepTogether,
    HRFlowable,
)

class NumberedCanvas(canvas.Canvas):
    """Canvas à 2 passes pour ajouter les numéros de page 'Page X sur Y' et l'en-tête."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))

        # En-tête sur les pages après la première
        if self._pageNumber > 1:
            self.drawString(
                40,
                841.89 - 30,
                "EST Tétouan – Compte Rendu : Automatisation et enrichissement des alertes Wazuh"
            )
            self.drawRightString(
                595.27 - 40,
                841.89 - 30,
                "Benryahi Nouhaida"
            )
            self.setStrokeColor(colors.HexColor("#CBD5E0"))
            self.setLineWidth(0.5)
            self.line(40, 841.89 - 33, 595.27 - 40, 841.89 - 33)

        # Pied de page (sur toutes les pages)
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(40, 35, 595.27 - 40, 35)

        self.drawString(
            40,
            24,
            "Module : Automatisation & Enrichissement des alertes Wazuh (SOC & SIEM)"
        )
        page_str = f"Page {self._pageNumber} sur {page_count}"
        self.drawRightString(595.27 - 40, 24, page_str)
        self.restoreState()


def get_scaled_image(img_path: Path, max_width: float = 500, max_height: float = 240) -> Image:
    """Charge une image et la redimensionne proportionnellement."""
    with PILImage.open(img_path) as pil_img:
        orig_w, orig_h = pil_img.size

    aspect = orig_h / orig_w
    target_w = min(max_width, float(orig_w))
    target_h = target_w * aspect

    if target_h > max_height:
        target_h = max_height
        target_w = target_h / aspect

    return Image(str(img_path), width=target_w, height=target_h)


def build_pdf():
    workspace = Path(__file__).parent.resolve()
    pdf_path = workspace / "COMPTE_RENDU_TP_AUTOMATISATION.pdf"
    images_dir = workspace / "images"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=42,
        bottomMargin=42,
    )

    styles = getSampleStyleSheet()

    # Couleurs de la charte
    primary = colors.HexColor("#1A365D")   # Bleu marine profond
    secondary = colors.HexColor("#2B6CB0") # Bleu université
    accent = colors.HexColor("#C53030")    # Rouge alerte
    text_dark = colors.HexColor("#2D3748")
    bg_light = colors.HexColor("#F7FAFC")
    bg_code = colors.HexColor("#1A202C")

    # Styles personnalisés
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=primary,
        spaceAfter=6,
    )

    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=secondary,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True,
    )

    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=primary,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=text_dark,
        spaceAfter=6,
        alignment=4, # Justifié
    )

    bullet_style = ParagraphStyle(
        "BulletDark",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=3,
        alignment=4,
    )

    meta_label = ParagraphStyle(
        "MetaLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=primary,
    )

    meta_val = ParagraphStyle(
        "MetaVal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=text_dark,
    )

    caption_style = ParagraphStyle(
        "CaptionStyle",
        parent=styles["Italic"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#4A5568"),
        alignment=1, # Centré
        spaceBefore=4,
        spaceAfter=8,
    )

    code_style = ParagraphStyle(
        "CodeText",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#EDF2F7"),
    )

    story = []

    # ---------------------------------------------------------
    # 0. EN-TÊTE ET CARTOUCHE INSTITUTIONNEL
    # ---------------------------------------------------------
    story.append(Paragraph("Compte rendu – TP : Automatisation et enrichissement des alertes Wazuh", title_style))
    story.append(HRFlowable(width="100%", thickness=2, color=secondary, spaceBefore=2, spaceAfter=8))

    meta_data = [
        [Paragraph("Établissement :", meta_label), Paragraph("École Supérieure de Technologie de Tétouan (EST Tétouan)", meta_val),
         Paragraph("Année universitaire :", meta_label), Paragraph("2026–2027", meta_val)],
        [Paragraph("Nom et prénom :", meta_label), Paragraph("<b>Benryahi Nouhaida</b>", meta_val),
         Paragraph("Date :", meta_label), Paragraph("24 novembre 2026", meta_val)],
        [Paragraph("Filière / Module :", meta_label), Paragraph("Sécurité Informatique – SOC / SIEM / SOAR", meta_val),
         Paragraph("Sujet :", meta_label), Paragraph("Automatisation & Enrichissement d'alertes Wazuh", meta_val)],
    ]
    meta_table = Table(meta_data, colWidths=[90, 185, 105, 135])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg_light),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # ---------------------------------------------------------
    # 1. ENVIRONNEMENT DU LAB
    # ---------------------------------------------------------
    story.append(Paragraph("1. Environnement et Architecture du Lab", h1_style))
    story.append(Paragraph(
        "Ce travail pratique prolonge les TP précédents (Découverte SIEM, Déploiement multi-agents et Mini-Projet). "
        "Le parc de test supervisé comprend :", body_style
    ))
    story.append(Paragraph("• <b>Manager Wazuh 4.14 (All-in-One) :</b> Machine Linux hébergeant le Manager, l'Indexer et le Dashboard (IP : <code>192.168.83.133</code>).", bullet_style))
    story.append(Paragraph("• <b>Agent Linux (Kali Linux) :</b> Machine virtuelle <code>LINUX_KALI</code>, ID 001 (IP : <code>192.168.83.132</code>), collectant les journaux système via <code>journald</code> et surveillée par FIM.", bullet_style))
    story.append(Paragraph("• <b>Agent Windows (Poste hôte) :</b> Machine physique <code>WIN_LAB</code>, ID 002 (IP : <code>192.168.83.1</code>), équipée de Sysmon v15.22 et collectant les canaux Event Logs Windows.", bullet_style))
    story.append(Paragraph("• <b>Serveurs applicatifs simulés :</b> <code>srv-web-01</code> (ID 003, IP : <code>192.168.83.135</code>) et <code>srv-db-prod-03</code> (ID 004, IP : <code>192.168.83.140</code>).", bullet_style))
    story.append(Paragraph("• <b>Environnement d'exécution :</b> Python 3.14 sous Windows PowerShell (workspace <code>tp_wazuh_starter</code>).", bullet_style))
    story.append(Paragraph("• <b>Plateforme Webhook externe :</b> Serveur d'écoute HTTP <code>https://webhook.site/7f14d7da-58f4-444a-a8af-12c3a3908475</code>.", bullet_style))

    # ---------------------------------------------------------
    # 2. CONTEXTE ET OBJECTIFS DU TP
    # ---------------------------------------------------------
    story.append(Paragraph("2. Contexte et Objectifs du TP", h1_style))
    story.append(Paragraph(
        "Dans un centre opérationnel de sécurité (SOC), un gestionnaire Wazuh génère des milliers d'alertes par jour dans "
        "<code>/var/ossec/logs/alerts/alerts.json</code>. Face à cette volumétrie, l'analyste fait face à la fatigue des alertes "
        "(<i>alert fatigue</i>) et au manque de contexte sur les logs bruts. Ce TP met en œuvre un pipeline d'automatisation "
        "de type mini-SOAR afin d'ingérer, agréger par tranche horaire, enrichir par score de menace, exporter des rapports "
        "et notifier les équipes en temps réel.", body_style
    ))

    # ---------------------------------------------------------
    # 3. ARCHITECTURE DU PIPELINE PYTHON
    # ---------------------------------------------------------
    story.append(Paragraph("3. Architecture et Pipeline du Script d'Automatisation", h1_style))
    story.append(Paragraph(
        "Le pipeline a été découpé de manière modulaire au sein de <code>tp_wazuh_starter</code> :", body_style
    ))
    story.append(Paragraph("• <b><code>parser.py</code> :</b> Lecture robuste d'alertes au format array JSON ou NDJSON (une alerte par ligne). Extraction sécurisée des champs (<code>timestamp</code>, <code>rule_id</code>, <code>src_ip</code>, etc.) avec tolérance aux alertes locales sans IP.", bullet_style))
    story.append(Paragraph("• <b><code>aggregator.py</code> :</b> Regroupement spatio-temporel par couple <code>(src_ip, fenêtre 60 min)</code>. Calcul du décompte d'attaques, de la sévérité maximale (<code>max_severity</code>), des cibles et des règles.", bullet_style))
    story.append(Paragraph("• <b><code>enricher.py</code> :</b> Module dédié calculant un score de menace de 0 à 100 et un tag de réputation (<code>high_risk</code>, <code>suspicious</code>, <code>low</code>), avec intégration de l'API AbuseIPDB et cache mémoire.", bullet_style))
    story.append(Paragraph("• <b><code>reporter.py</code> :</b> Export des résultats horodatés dans <code>reports/</code> au format JSON (ingestion SOAR) et CSV (tableur).", bullet_style))
    story.append(Paragraph("• <b><code>notifier.py</code> :</b> Affichage console sous forme de tableau formaté et émission d'un payload JSON via HTTP POST vers le Webhook.", bullet_style))
    story.append(Paragraph("• <b><code>main.py</code> :</b> Orchestrateur CLI pilotant les étapes avec paramètres (<code>-i</code>, <code>-w</code>, <code>-t</code>, <code>--enrich</code>, <code>--webhook</code>).", bullet_style))

    # ---------------------------------------------------------
    # 4. DONNÉES DE TEST ET SCÉNARIOS
    # ---------------------------------------------------------
    story.append(Paragraph("4. Données de Test et Scénarios Réalistes (alerts_sample.json)", h1_style))
    story.append(Paragraph(
        "Un échantillon de <b>137 alertes Wazuh réalistes</b> a été généré via <code>generate_alerts_dataset.py</code> "
        "pour tester la détection multi-scénarios :", body_style
    ))

    table_data = [
        [Paragraph("<b>Scénario d'attaque</b>", meta_label), Paragraph("<b>Hôte cible</b>", meta_label),
         Paragraph("<b>IP Source</b>", meta_label), Paragraph("<b>Alertes</b>", meta_label),
         Paragraph("<b>Règles Wazuh</b>", meta_label), Paragraph("<b>Qualification SOC</b>", meta_label)],
        [Paragraph("Brute-Force SSH massif", meta_val), Paragraph("LINUX_KALI, srv-db-prod-03", meta_val),
         Paragraph("203.0.113.45", meta_val), Paragraph("39", meta_val), Paragraph("5710, 5503, 2502, 5712, 5720", meta_val), Paragraph("<font color='#C53030'><b>high_risk (90)</b></font>", meta_val)],
        [Paragraph("Scan Web & Injection SQL", meta_val), Paragraph("srv-web-01", meta_val),
         Paragraph("45.33.32.156", meta_val), Paragraph("28", meta_val), Paragraph("31106, 31103, 31101", meta_val), Paragraph("<font color='#C53030'><b>high_risk (90)</b></font>", meta_val)],
        [Paragraph("Logon Failure Windows (RDP/SMB)", meta_val), Paragraph("WIN_LAB", meta_val),
         Paragraph("198.51.100.201", meta_val), Paragraph("18", meta_val), Paragraph("60122 (EventID 4625)", meta_val), Paragraph("<font color='#DD6B20'><b>suspicious (60)</b></font>", meta_val)],
        [Paragraph("Récidive d'attaque (Fenêtre H+1)", meta_val), Paragraph("LINUX_KALI", meta_val),
         Paragraph("203.0.113.45", meta_val), Paragraph("16", meta_val), Paragraph("5710", meta_val), Paragraph("<font color='#DD6B20'><b>suspicious (60)</b></font>", meta_val)],
        [Paragraph("Connexion C2 Sysmon PowerShell", meta_val), Paragraph("WIN_LAB", meta_val),
         Paragraph("185.220.101.5", meta_val), Paragraph("8", meta_val), Paragraph("100100 (EventID 3)", meta_val), Paragraph("<font color='#DD6B20'><b>suspicious (60)</b></font>", meta_val)],
        [Paragraph("Scans lents & reconnaissance", meta_val), Paragraph("LINUX_KALI", meta_val),
         Paragraph("82.165.197.1 ...", meta_val), Paragraph("7, 6, 3, 2, 1", meta_val), Paragraph("5710", meta_val), Paragraph("suspicious / low (20)", meta_val)],
        [Paragraph("Alertes locales sans IP (FIM, Sudo)", meta_val), Paragraph("LINUX_KALI, WIN_LAB", meta_val),
         Paragraph("<i>(Aucune)</i>", meta_val), Paragraph("6", meta_val), Paragraph("550, 5404, 92031", meta_val), Paragraph("Ignoré sans erreur", meta_val)],
    ]
    scenarios_table = Table(table_data, colWidths=[110, 105, 80, 42, 95, 83])
    scenarios_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), primary),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_light]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(scenarios_table)
    story.append(Spacer(1, 10))

    # ---------------------------------------------------------
    # 5. PREUVES DE FONCTIONNEMENT ET CAPTURES
    # ---------------------------------------------------------
    story.append(Paragraph("5. Exécution et Preuves de Fonctionnement", h1_style))

    # 5.1 PowerShell
    story.append(Paragraph("5.1 Exécution dans le terminal Windows PowerShell", h2_style))
    story.append(Paragraph(
        "La commande principale a été exécutée avec une fenêtre temporelle de 60 minutes, un seuil d'alerte de 5 événements "
        "et la notification Webhook :", body_style
    ))

    cmd_text = "python main.py -i alerts_sample.json -w 60 -t 5 --webhook https://webhook.site/7f14d7da-58f4-444a-a8af-12c3a3908475"
    cmd_box = Table([[Paragraph(cmd_text, code_style)]], colWidths=[515])
    cmd_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg_code),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(cmd_box)
    story.append(Spacer(1, 6))

    img1_path = images_dir / "capture1_terminal.png"
    if img1_path.exists():
        story.append(KeepTogether([
            get_scaled_image(img1_path, max_width=515, max_height=230),
            Paragraph("Figure 1 – Exécution du script Python dans le terminal PowerShell avec tableau d'enrichissement et statut 200.", caption_style),
        ]))

    story.append(Paragraph(
        "<b>Résultats d'exécution :</b> 137 alertes chargées, 131 avec IP source (6 alertes FIM/Sudo locales ignorées proprement), "
        "12 groupes (IP × période) identifiés. Le scoring attribue un statut <code>high_risk</code> (score 90) à <code>203.0.113.45</code> "
        "et <code>45.33.32.156</code>. L'émission Webhook s'est achevée avec succès (<code>[OK] Webhook envoyé via urllib → status 200</code>).", body_style
    ))
    story.append(Spacer(1, 6))

    # 5.2 Webhook.site
    story.append(Paragraph("5.2 Réception de la notification sur Webhook.site", h2_style))
    img2_path = images_dir / "capture2_webhook.png"
    if img2_path.exists():
        story.append(KeepTogether([
            get_scaled_image(img2_path, max_width=515, max_height=230),
            Paragraph("Figure 2 – Payload JSON enrichi reçu en direct sur le serveur Webhook.site depuis le réseau de Tétouan (196.65.252.6).", caption_style),
        ]))

    story.append(Paragraph(
        "<b>Validation de la réception :</b> La requête HTTP POST a été reçue avec le code <code>200 OK</code>, une taille de 1.4 kB, "
        "émise par <code>Python-urllib/3.14</code>. Le corps JSON contient la source <code>tp-wazuh-automatisation</code>, "
        "le seuil (<code>5</code>), le décompte de 7 IP suspectes et le détail complet de chaque groupe d'attaquants.", body_style
    ))
    story.append(Spacer(1, 6))

    # 5.3 Rapport CSV
    story.append(Paragraph("5.3 Rapport synthétique exporté au format CSV", h2_style))
    img3_path = images_dir / "capture3_excel.jpg"
    if img3_path.exists():
        story.append(KeepTogether([
            get_scaled_image(img3_path, max_width=515, max_height=210),
            Paragraph("Figure 3 – Extrait du rapport CSV exporté automatiquement (alert_summary_*.csv) ouvert dans Microsoft Excel.", caption_style),
        ]))

    story.append(Paragraph(
        "<b>Exploitabilité des données :</b> Le fichier CSV généré dans <code>reports/</code> intègre les colonnes "
        "<code>src_ip</code>, <code>period</code>, <code>count</code>, <code>max_severity</code>, <code>reputation</code>, "
        "<code>score</code>, <code>hosts</code> et <code>rules</code>, permettant une analyse rapide par les analystes SOC ou les décideurs.", body_style
    ))
    story.append(Spacer(1, 8))

    # ---------------------------------------------------------
    # 6. RÉFLEXION SUR LES LIMITES DE L'AUTOMATISATION
    # ---------------------------------------------------------
    story.append(Paragraph("6. Réflexion sur les Limites de l'Automatisation (Livrable 5)", h1_style))
    story.append(Paragraph(
        "L'automatisation du traitement des alertes apporte une valeur ajoutée indiscutable pour réduire le bruit, "
        "mais comporte plusieurs limites opérationnelles majeures :", body_style
    ))
    story.append(Paragraph("1. <b>Risque de faux positifs et de déni de service auto-infligé :</b> Un script se basant sur un seuil purement quantitatif (ex. ≥ 5 échecs) peut bloquer par erreur une adresse IP critique, telle qu'une passerelle VPN d'entreprise, un proxy sortant ou un serveur de supervision interne mal configuré.", bullet_style))
    story.append(Paragraph("2. <b>Perte de contexte métier :</b> Une machine hébergeant une base de production critique ne doit pas être traitée avec la même priorité qu'un poste de travail standard. L'automatisation pure manque de discernement contextuel sans un inventaire précis des actifs (<i>Asset Management</i>).", bullet_style))
    story.append(Paragraph("3. <b>Usurpation d'adresse IP (<i>IP Spoofing</i>) :</b> Si un attaquant falsifie les adresses sources dans des protocoles sans état (UDP, DNS), un blocage automatique à la volée couperait l'accès à un service légitime indispensable.", bullet_style))
    story.append(Paragraph("4. <b>Dépendance aux services tiers de Threat Intelligence :</b> L'interrogation d'API externes comme AbuseIPDB ou VirusTotal introduit de la latence réseau, un risque d'épuisement des quotas (<i>rate limiting</i>) et une vulnérabilité de disponibilité en cas de panne distante.", bullet_style))
    story.append(Paragraph("5. <b>Nécessité absolue de la validation humaine (<i>Human-in-the-loop</i>) :</b> Dans une chaîne SOAR de production, l'automatisation doit se cantonner au pré-filtrage, à l'agrégation et à l'enrichissement. Toute mesure destructive (bannissement d'IP au pare-feu, révocation de compte) doit faire l'objet d'une validation explicite par l'analyste SOC.", bullet_style))
    story.append(Spacer(1, 8))

    # ---------------------------------------------------------
    # 7. QUESTIONS DE SYNTHÈSE SOC
    # ---------------------------------------------------------
    story.append(Paragraph("7. Réponses aux Questions de Synthèse SOC (Section 13)", h1_style))

    q1_text = (
        "<b>Question 1 : Pourquoi l'enrichissement (asset + user + IOC) change-t-il la priorité d'une alerte ?</b><br/>"
        "<i>Réponse :</i> Une alerte brute isolée (ex. 5 tentatives infructueuses de connexion SSH) présente une sévérité modérée. "
        "Cependant, le croisement des informations d'enrichissement transforme l'évaluation de la menace : si l'actif (<b>Asset</b>) "
        "est le serveur de production contenant des données sensibles (<code>srv-db-prod-03</code>), si l'utilisateur (<b>User</b>) "
        "visé est <code>root</code> ou <code>DomainAdmin</code>, et si l'indicateur (<b>IOC</b>) est répertorié sur AbuseIPDB avec un score de "
        "malveillance élevé (nœud Tor ou botnet actif), l'événement passe immédiatement d'une alerte de routine à un "
        "<b>incident critique prioritaire (P1)</b> nécessitant une réaction immédiate."
    )
    story.append(Paragraph(q1_text, body_style))
    story.append(Spacer(1, 4))

    q2_text = (
        "<b>Question 2 : Quels risques y a-t-il à bloquer automatiquement une IP à partir d'un simple compteur ?</b><br/>"
        "<i>Réponse :</i> Le blocage aveugle sur compteur quantitatif expose à trois risques : (1) bannir un employé légitime ayant "
        "oublié son mot de passe ou un script d'administration dont le secret a expiré ; (2) bloquer une passerelle NAT mutualisée "
        "ou un proxy d'entreprise, coupant l'accès à des centaines d'utilisateurs distants ; (3) être victime d'une attaque par "
        "déni de service induite, où l'attaquant envoie volontairement des requêtes erronées en usurpant l'IP d'un partenaire "
        "pour pousser le système à le bloquer lui-même."
    )
    story.append(Paragraph(q2_text, body_style))
    story.append(Spacer(1, 4))

    q3_text = (
        "<b>Question 3 : Comment distinguerez-vous un scan légitime (vulnérabilité management) d'une attaque réelle ?</b><br/>"
        "<i>Réponse :</i> La distinction s'opère par : (1) <b>l'adresse IP source</b>, qui doit figurer dans la liste blanche (<i>whitelist</i>) "
        "des scanners d'audit autorisés (Qualys, Nessus, OpenVAS) ; (2) <b>le calendrier opérationnel</b>, les scans étant planifiés "
        "lors de fenêtres de maintenance officielles ; (3) <b>les signatures d'en-tête (User-Agent)</b> propres aux outils d'audit ; "
        "(4) <b>le comportement applicatif</b> : un scan légitime sonde la présence d'une vulnérabilité ou d'une bannière de façon non "
        "destructive, tandis qu'une attaque réelle tente d'injecter une charge utile active (exploit, SQLi complexe, reverse shell)."
    )
    story.append(Paragraph(q3_text, body_style))
    story.append(Spacer(1, 4))

    q4_text = (
        "<b>Question 4 : Que se passe-t-il si l'API d'enrichissement (AbuseIPDB, MISP...) est indisponible ?</b><br/>"
        "<i>Réponse :</i> Sans précaution, le pipeline se bloquerait en attente réseau (<i>freeze</i>) ou planterait brutalement sur exception HTTP. "
        "Les bonnes pratiques intégrées à notre module <code>enricher.py</code> sont : (1) un <b>timeout réseau strict</b> (8 secondes) ; "
        "(2) un <b>cache mémoire local</b> évitant les requêtes redondantes ; (3) un mécanisme de <b>dégradation gracieuse</b> "
        "(<i>graceful degradation</i>) qui bascule automatiquement sur les règles heuristiques internes (scoring Mock basé sur le volume "
        "et la sévérité Wazuh) pour continuer à générer les alertes sans rupture de service."
    )
    story.append(Paragraph(q4_text, body_style))
    story.append(Spacer(1, 4))

    q5_text = (
        "<b>Question 5 : Où placeriez-vous la validation humaine dans votre pipeline (auto / semi-auto / manuel) ?</b><br/>"
        "<i>Réponse :</i> Le découpage optimal en production comprend trois niveaux :<br/>"
        "• <b>100% Automatique (Triage & Enrichissement) :</b> Collecte des alertes, parsing, agrégation spatio-temporelle, "
        "scoring de réputation et génération des rapports de synthèse.<br/>"
        "• <b>Semi-Automatique (Containment & Réponse Active) :</b> Les actions destructives (bannissement d'IP au pare-feu, isolation d'hôte, "
        "verrouillage de compte) déclenchent une notification interactive (Slack/Teams/Webhook). L'analyste examine le contexte et clique sur "
        "« Valider le blocage ».<br/>"
        "• <b>Manuel (Investigation & Remédiation globale) :</b> Analyse forensique approfondie, reverse engineering et correction définitive des failles."
    )
    story.append(Paragraph(q5_text, body_style))
    story.append(Spacer(1, 8))

    # ---------------------------------------------------------
    # 8. CONCLUSION
    # ---------------------------------------------------------
    story.append(Paragraph("8. Conclusion", h1_style))
    story.append(Paragraph(
        "Ce travail pratique illustre la transition d'une détection passive dans Wazuh vers une <b>posture proactive et contextualisée "
        "de réponse aux incidents</b>. Grâce à un pipeline modulaire en Python, nous avons automatisé le prétraitement des flux "
        "d'alertes, prouvant qu'un enrichissement efficace permet de hiérarchiser les menaces réelles tout en préservant le rôle "
        "décisionnel indispensable de l'analyste SOC.", body_style
    ))

    # Génération du document
    print(f"[+] Construction du document PDF : {pdf_path}...")
    doc.build(story, canvasmaker=NumberedCanvas)

    if pdf_path.exists():
        size_kb = pdf_path.stat().st_size / 1024
        print(f"[SUCCÈS] Document PDF généré avec succès : {pdf_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    build_pdf()
