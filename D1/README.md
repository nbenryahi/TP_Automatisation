# Devoir 1 – Analyse Volumétrique & Agrégation de 1 000 Alertes Wazuh

**Année universitaire :** 2026–2027 – EST Tétouan  
**Étudiante :** Benryahi Nouhaida  
**Module :** Automatisation et enrichissement des alertes (SOC & SIEM)  

---

## 🎯 Objectif du Devoir 1

Dans ce premier devoir, l'objectif est de valider le pipeline d'automatisation développé lors du TP face à un jeu de données réel et volumineux de **1 000 alertes Wazuh** (`DEVOIR__wazuh_alerts_1000.json`).

Il s'agit de prouver que notre solution :
1. Gère efficacement le format streaming **NDJSON** (une alerte par ligne).
2. Traite sans latence 1 000 événements de production.
3. Filtre avec résilience les alertes internes sans adresse IP source.
4. Agrège les attaques par fenêtre temporelle de 60 minutes et par `src_ip`.
5. Génère des synthèses décisionnelles directement exploitables en CSV et JSON.

---

## ⚙️ Commande d'Exécution

Depuis la racine du projet ou depuis le dossier `TP/` :

```bash
python TP/main.py -i D1/DEVOIR__wazuh_alerts_1000.json -w 60 -t 2
```

---

## 📊 Résultats et Métriques Clés

* **Volume total analysé :** 1 000 alertes Wazuh
* **Alertes avec adresse IP source (`src_ip`) :** 315 alertes
* **Alertes système/locales sans IP (filtrées avec succès) :** 685 alertes
* **Groupes identifiés (IP × tranche de 60 min) :** 275 groupes
* **Seuil d'alerte prioritaire ($t \ge 2$) :** 36 groupes suspects détectés

---

## 🚨 Principaux Attaquants Détectés (Sévérité 10)

L'enrichissement et l'agrégation ont permis d'isoler immédiatement les adresses IP les plus dangereuses ciblant l'infrastructure :

| Adresse IP Source | Sévérité Max | Qualification | Nb Alertes (par heure) | Hôtes ciblés | Règles Wazuh clés |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **`185.220.101.45`** | **10** | **high_risk** | 3 | `backup-09`, `fw-gateway`, `web-server-01` | `5712` (SSHD brute force) |
| **`193.32.162.151`** | **10** | **high_risk** | 3 | `fw-gateway`, `proxy-10` | `5712`, `5720` (Multiple auth failures) |
| **`91.200.12.87`** | **10** | **high_risk** | 3 | `backup-09`, `web-server-01` | `5712` (SSHD brute force) |
| **`103.27.202.11`** | **10** | **high_risk** | 2 | `proxy-10`, `web-server-01`, `db-server-02` | `5712`, `31103` (SQL Injection) |
| **`45.33.32.156`** | **10** | **high_risk** | 2 | `mail-server-06`, `web-server-01`, `db-server-02` | `5712`, `31101` (Path Traversal) |
| **`5.188.86.45`** | **10** | **high_risk** | 2 | `proxy-10`, `web-server-01`, `app-server-03` | `5712`, `31103` (SQLi) |

---

## 📁 Livrables Générés dans `D1/reports/`

1. **`alert_summary_devoir1.csv` :** Tableau synthétique exploitable sous Excel avec les colonnes `src_ip`, `period`, `count`, `max_severity`, `reputation`, `score`, `hosts`, `rules`.
2. **`alert_summary_devoir1.json` :** Fichier structuré complet prêt à être ingéré dans une plateforme SOAR ou un SIEM pour réponse automatisée.
