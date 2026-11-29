# TP & Devoirs : Automatisation et Enrichissement des Alertes Wazuh

**Année universitaire 2026–2027 – École Supérieure de Technologie de Tétouan (EST Tétouan)**  
**Étudiante :** Benryahi Nouhaida  
**Module :** Automatisation et enrichissement des alertes / SOC & SIEM  

---

## 📁 Structure du Dépôt

Conformément à la structure demandée par le professeur, ce dépôt est organisé en trois modules principaux :

```text
TP_Automatisation/
│
├── 📁 TP/                 --> Travaux Pratiques : Pipeline complet d'automatisation
│   ├── main.py            --> Orchestrateur CLI principal
│   ├── parser.py          --> Ingestion et parsing robuste (JSON / NDJSON)
│   ├── aggregator.py      --> Agrégation spatio-temporelle (fenêtre de 60 min)
│   ├── enricher.py        --> Scoring de menace & réputation (Mock / AbuseIPDB)
│   ├── reporter.py        --> Export des synthèses en CSV et JSON
│   ├── notifier.py        --> Affichage console + envoi Webhook (HTTP POST)
│   ├── alerts_sample.json --> Jeu de test complet de 137 alertes Wazuh
│   ├── COMPTE_RENDU_TP_AUTOMATISATION.pdf --> Rapport officiel rédigé (4 pages)
│   ├── images/            --> Captures d'écran de validation (Terminal, Webhook, Excel)
│   └── reports/           --> Rapports générés lors des tests
│
├── 📁 D1/ (Devoir 1)      --> Analyse volumétrique de 1 000 alertes réelles
│   ├── DEVOIR__wazuh_alerts_1000.json --> Dataset de 1000 alertes Wazuh
│   └── reports/           --> Synthèse agrégée et enrichie (JSON & CSV)
│
├── 📁 D2/ (Devoir 2)      --> Challenge CTF et extraction automatisée du Flag
│   ├── wazuh_alerts_advanced_ctf.json --> Dataset CTF de 1 117 alertes
│   ├── solve_ctf.py       --> Script automatisé de reconstitution de la Kill Chain
│   ├── FLAG.txt           --> Flag découvert : Wazuh{4ut0m4t3d_3nr1chm3nt_m4st3r_2026}
│   └── reports/           --> Synthèse globale des attaques du CTF
│
├── .gitignore
└── README.md
```

---

## 🚀 Étapes d'Exécution

### 1. Travaux Pratiques (`TP/`)

Pour tester le pipeline d'automatisation et d'enrichissement sur l'échantillon d'alertes :

```bash
cd TP
python main.py -i alerts_sample.json -w 60 -t 5 --webhook https://webhook.site/votre-uuid
```

Ce script effectue :
1. **Le chargement et parsing** des alertes (137 alertes chargées, gestion résiliente des champs manquants).
2. **L'agrégation par couple `(src_ip, tranche horaire)`** sur une fenêtre de 60 minutes.
3. **L'enrichissement** attribuant un score (0 à 100) et un niveau de menace (`high_risk`, `suspicious`, `low`).
4. **L'export des rapports** dans `TP/reports/` (fichiers `.csv` et `.json`).
5. **La notification** en console et l'envoi du payload JSON vers l'URL Webhook.

---

### 2. Devoir 1 (`D1/`)

Traitement automatisé du flux massif de 1 000 alertes Wazuh :

```bash
python TP/main.py -i D1/DEVOIR__wazuh_alerts_1000.json -w 60 -t 2
```

---

### 3. Devoir 2 (`D2/`) : CTF & Détection du Flag

Exécution du script d'analyse automatisée de la chaîne d'attaque (Cyber Kill Chain) :

```bash
python D2/solve_ctf.py
```

Le script reconstruit automatiquement les 5 étapes de l'attaque ciblée :
* **Étape 1 [Téléchargement curl]** : Détection du binaire malveillant `/tmp/.cache_V2F6dWh7NHV`
* **Étape 2 [Exécution processus]** : Paramètre d'exécution `--stage 0MG00dDNkXz`
* **Étape 3 [Persistance Cron]** : Tâche planifiée furtive avec `--beacon NucjFjaG0zb`
* **Étape 4 [Communication C2]** : Données de balise réseau `nRfbTRzdDNy`
* **Étape 5 [Évasion FIM]** : Fichier système caché `/var/tmp/.systemd-XzIwMjZ9`

Assemblage et décodage Base64 du drapeau :
$$\text{FLAG} = \mathbf{Wazuh\{4ut0m4t3d\_3nr1chm3nt\_m4st3r\_2026\}}$$
