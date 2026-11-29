# Compte rendu – TP : Automatisation et enrichissement des alertes Wazuh

**Année universitaire 2026–2027 – École Supérieure de Technologie de Tétouan (EST Tétouan)**  
**Nom et prénom :** Benryahi Nouhaida  
**Filière :** Sécurité Informatique & Administration Réseaux / SOC & SIEM  
**Date :** 24 novembre 2026  

---

## 1. Environnement et Architecture du Lab

Ce TP prolonge directement nos travaux pratiques précédents sur Wazuh (TP Découverte, TP Déploiement multi-agents et Mini-Projet de détection). L'environnement opérationnel est composé des machines suivantes :

* **Manager Wazuh 4.14 (All-in-One) :** Machine Linux hébergeant le Manager Wazuh, l'Indexer et le Dashboard (`192.168.83.133`).
* **Agent Linux (Kali Linux) :** Machine virtuelle `LINUX_KALI`, ID 001 (`192.168.83.132`), collectant les logs système via `journald` et surveillée par FIM.
* **Agent Windows (Poste hôte) :** Machine physique `WIN_LAB`, ID 002 (`192.168.83.1`), surveillée par Sysmon v15.22 et les Event Logs Windows.
* **Serveurs d'application simulés :** `srv-web-01` (ID 003, IP `192.168.83.135`) et `srv-db-prod-03` (ID 004, IP `192.168.83.140`).
* **Environnement de développement :** Python 3.14 sous Windows / PowerShell dans le workspace `tp_wazuh_starter`.
* **Plateforme de notification externe :** Serveur d'écoute Webhook `https://webhook.site/7f14d7da-58f4-444a-a8af-12c3a3908475`.

---

## 2. Contexte et Objectifs du TP

Dans nos TP précédents, nous avons configuré la remontée d'événements et observé la création d'alertes dans le Dashboard Wazuh. Cependant, en contexte d'entreprise ou de centre opérationnel de sécurité (SOC) :
1. **Saturation de l'analyste (*Alert Fatigue*) :** Un gestionnaire Wazuh de production accumule des centaines d'alertes par heure dans `/var/ossec/logs/alerts/alerts.json`. Examiner chaque alerte individuellement à la main est irréalisable.
2. **Manque de contextualisation des logs bruts :** Une alerte brute signale uniquement un échec d'authentification ou un scan, sans préciser le niveau de menace global de l'adresse IP source, le nombre de machines ciblées dans le parc ni sa réputation cyber.
3. **Besoin d'automatisation SOAR (*Security Orchestration, Automation and Response*) :** Il est nécessaire d'automatiser le parsing des alertes, leur agrégation par fenêtre temporelle (ex. 60 min), l'enrichissement par score de menace, la génération de rapports décisionnels (CSV/JSON) et la notification instantanée aux analystes via Webhook.

---

## 3. Architecture et Pipeline du Script d'Automatisation

Le pipeline implémenté dans le dossier `tp_wazuh_starter` est structuré en modules Python indépendants et maintenables :

```text
[ Wazuh Manager : alerts.json / API ]
                 │
                 ▼
     [ Étape 1 : parser.py ] ───────► Ingestion JSON / NDJSON + extraction résiliente (.get())
                 │
                 ▼
   [ Étape 2 : aggregator.py ] ─────► Regroupement spatio-temporel par (src_ip, fenêtre 60 min)
                 │
                 ▼
    [ Étape 3 : enricher.py ] ──────► Qualification de réputation et scoring (Mock / AbuseIPDB)
                 │
        ┌────────┴────────┐
        ▼                 ▼
[ Étape 4 : reporter.py ]   [ Étape 5 : notifier.py ]
   Rapports CSV & JSON       Console & Webhook.site (HTTP 200 OK)
```

### Détail des modules développés :
* **`main.py`** : Point d'entrée en ligne de commande acceptant les paramètres `-i/--input`, `-w/--window`, `-t/--threshold`, `--enrich` (`mock`, `abuseipdb`), et `--webhook`.
* **`parser.py`** : Décode aussi bien les tableaux JSON classiques (`[ ... ]`) que les formats de streaming NDJSON (une alerte par ligne). Utilise des accès sécurisés pour ne pas échouer sur les alertes système locales dépourvues de champ `src_ip`.
* **`aggregator.py`** : Regroupe les alertes par tranche temporelle (arrondi à la fenêtre en minutes) et par adresse IP source. Calcule le volume, la sévérité maximale (`max_severity`), la liste unique des hôtes attaqués et la liste des règles déclenchées.
* **`enricher.py`** : Calcule un score de risque de 0 à 100 et un tag de réputation (`high_risk`, `suspicious`, `low`). Intègre un connecteur pour l'API AbuseIPDB avec gestion de cache mémoire pour respecter les quotas.
* **`reporter.py`** : Génère automatiquement deux rapports horodatés dans `reports/` : un fichier `.json` structuré pour ingestion automatisée et un fichier `.csv` pour analyse bureautique.
* **`notifier.py`** : Affiche un tableau récapitulatif formaté en console et expédie un payload JSON via HTTP POST vers le Webhook avec fallback automatique en bibliothèque standard (`urllib.request`).
* **`generate_alerts_dataset.py`** : Générateur d'échantillons réalistes pour tester et valider le pipeline à l'échelle.

---

## 4. Données de Test et Scénarios Réalistes (`alerts_sample.json`)

Un jeu de données de **137 alertes Wazuh réalistes** a été injecté dans `alerts_sample.json`, couvrant les scénarios représentatifs de notre lab :

| N° | Scénario d'attaque | Hôtes ciblés | IP Source | Nb alertes | Règles Wazuh associées | Analyse et classification SOC |
| :---: | :--- | :--- | :--- | :---: | :--- | :--- |
| **1** | **Brute-Force SSH massif** | `LINUX_KALI`, `srv-db-prod-03` | `203.0.113.45` | **39** | `5710`, `5503`, `2502`, `5712`, `5720` | Attaque répétée avec 20+ dictionnaires, sévérité 10 $\rightarrow$ **HIGH RISK (Score 90)** |
| **2** | **Scan Web & Injection SQL** | `srv-web-01` | `45.33.32.156` | **28** | `31106`, `31103` (SQLi), `31101` (Path Traversal) | Exploitation web active sur Nginx $\rightarrow$ **HIGH RISK (Score 90)** |
| **3** | **Logon Failure Windows (RDP/SMB)** | `WIN_LAB` | `198.51.100.201` | **18** | `60122` (EventID 4625 Security) | Tentatives de connexion sur comptes Windows $\rightarrow$ **SUSPICIOUS (Score 60)** |
| **4** | **Récidive d'attaque (Fenêtre H+1)** | `LINUX_KALI` | `203.0.113.45` | **16** | `5710` | Attaquant récidivant 1h plus tard $\rightarrow$ **SUSPICIOUS (Score 60)** |
| **5** | **Connexion C2 Sysmon PowerShell** | `WIN_LAB` | `185.220.101.5` | **8** | `100100` (Sysmon EventID 3) | Connexion externe suspecte powershell.exe $\rightarrow$ **SUSPICIOUS (Score 60)** |
| **6** | **Scans discrets & reconnaissance** | Multiples | `82.165.197.1`, `91.240.118.172`, `192.0.2.88`... | 7, 6, 3, 2, 1 | `5710` | Permet de vérifier le seuil minimal ($t \ge 5$). Les scans $\le 3$ sont classés **LOW**. |
| **7** | **Alertes locales sans IP source** | `LINUX_KALI`, `WIN_LAB` | *(Aucune)* | **6** | `550` (FIM `/opt/app`), `5404` (Sudo fail), `92031` (Sysmon) | Valide la robustesse du filtrage face aux données partielles. |

---

## 5. Exécution et Preuves de Fonctionnement

### 5.1 Exécution dans le terminal PowerShell

La commande suivante a été exécutée :
```powershell
python main.py -i alerts_sample.json -w 60 -t 5 --webhook https://webhook.site/7f14d7da-58f4-444a-a8af-12c3a3908475
```

![Figure 1 : Exécution du script Python dans le terminal PowerShell](images/capture1_terminal.png)
*Figure 1 – Exécution du script Python d'agrégation, calcul des scores de risque et envoi webhook.*

**Observations :**
* Le script a chargé les **137 alertes**.
* **131 alertes** possédaient une adresse IP source (les 6 alertes locales FIM/Sudo/Sysmon ont été ignorées sans lever d'erreur).
* **12 groupes** (IP $\times$ tranche horaire de 60 minutes) ont été identifiés.
* L'enrichissement a correctement qualifié les IP au-dessus du seuil de 5 événements :
  * `203.0.113.45` (39 événements, sévérité 10) : classée en **`high_risk`** avec un score de **90**.
  * `45.33.32.156` (28 événements, sévérité 8) : classée en **`high_risk`** avec un score de **90**.
  * `198.51.100.201`, `185.220.101.5`, `82.165.197.1`, `91.240.118.172` : classées en **`suspicious`** avec un score de **60**.
* Les rapports `alert_summary_20261124_112101.json` et `.csv` ont été générés.
* Le webhook a été émis avec succès : `[OK] Webhook envoyé via urllib → status 200`.

---

### 5.2 Notification reçue sur Webhook.site

La requête HTTP POST a été reçue en direct sur le serveur de test :

![Figure 2 : Réception de la notification Webhook sur Webhook.site](images/capture2_webhook.png)
*Figure 2 – Réception du payload JSON enrichi sur le service Webhook de test.*

**Détails de la transaction HTTP :**
* **Statut de réponse :** `POST 200 OK`
* **Source émettrice :** Client Python `Python-urllib/3.14` depuis le réseau de Tétouan (`196.65.252.6`).
* **Format des données :** `application/json` (1.4 kB).
* **Contenu du payload :** Contient la clé `"source": "tp-wazuh-automatisation"`, le seuil configuré (`"threshold": 5`), le nombre d'IP prioritaires (`"count_ips": 7`), et le détail de chaque attaquant avec son score de risque et ses règles Wazuh déclenchées.

---

### 5.3 Rapport d'analyse généré au format CSV

Le fichier `reports/alert_summary_20261124_112101.csv` ouvert dans Microsoft Excel :

![Figure 3 : Rapport synthétique CSV généré visualisé dans Excel](images/capture3_excel.jpg)
*Figure 3 – Extrait du rapport CSV exporté automatiquement avec les métriques et scores d'enrichissement.*

**Structure des données du rapport :**
* **`src_ip`** : Adresse IP de l'attaquant.
* **`period`** : Tranche temporelle ISO-8601 (arrondie au début de l'heure).
* **`count`** : Nombre total d'alertes associées.
* **`max_severity`** : Niveau de criticité Wazuh le plus élevé atteint lors de la session.
* **`reputation`** : Qualification du risque (`high_risk`, `suspicious`, `low`).
* **`score`** : Note de risque normalisée sur 100.
* **`hosts`** : Machines du parc ciblées par l'IP.
* **`rules`** : Identifiants des règles Wazuh ayant correspondu.

---

## 6. Réflexion sur les Limites de l'Automatisation (Livrable 5)

L'automatisation du traitement des alertes apporte une valeur ajoutée évidente pour réduire le bruit, mais comporte plusieurs limites opérationnelles majeures :

1. **Le risque de faux positifs et de déni de service auto-infligé :** Un script d'automatisation se basant uniquement sur un compteur volumétrique (ex. $\ge 5$ échecs) peut bloquer par erreur une adresse IP critique, telle qu'une passerelle VPN d'entreprise, un proxy sortant ou un serveur de monitoring interne mal configuré.
2. **La perte de contexte métier :** Une machine hébergeant une base de données de production ne doit pas être traitée avec la même priorité qu'un poste de travail bureautique standard. L'automatisation pure manque de discernement contextuel sans un inventaire précis des actifs (*Asset Management*).
3. **L'usurpation d'adresse IP (*IP Spoofing*) :** Si un attaquant falsifie les adresses sources dans des protocoles sans état (comme UDP ou DNS), un blocage automatique à la volée couperait l'accès à un service légitime indispensable.
4. **La dépendance aux services tiers de Threat Intelligence :** Interroger une API externe comme AbuseIPDB ou VirusTotal introduit de la latence réseau, un risque d'épuisement des quotas (*rate limiting*) et une vulnérabilité de disponibilité si le service distant tombe en panne.
5. **La nécessité impérative de la validation humaine (*Human-in-the-loop*) :** Dans une chaîne SOAR de production, l'automatisation doit se cantonner au pré-filtrage, à l'agrégation et à l'enrichissement. Toute mesure destructive ou bloquante (bannissement d'IP au pare-feu, révocation de compte utilisateur) doit faire l'objet d'une confirmation explicite par un analyste SOC.

---

## 7. Réponses aux Questions de Synthèse SOC (Section 13)

### Question 1 : Pourquoi l'enrichissement (asset + user + IOC) change-t-il la priorité d'une alerte ?
**Réponse :**  
Une alerte brute isolée (par exemple 5 tentatives infructueuses de connexion SSH) présente une sévérité modérée. Cependant, le croisement des informations d'enrichissement transforme totalement l'évaluation de la menace :
* **L'actif (*Asset*) :** Si la machine visée est le serveur de bases de données de production (`srv-db-prod-03`), l'impact potentiel sur l'activité de l'entreprise est critique, contrairement à une attaque sur une VM de test.
* **L'utilisateur (*User*) :** Si l'attaquant cible spécifiquement le compte `root` ou `DomainAdmin`, il s'agit d'une tentative d'élévation de privilèges à haut privilège.
* **L'indicateur de compromission (*IOC*) :** Si l'adresse IP source est répertoriée sur AbuseIPDB avec un score de confiance malveillant supérieur à 90% (ex. botnet connu ou nœud de sortie Tor), l'événement cesse d'être une anomalie courante pour devenir un **incident de sécurité majeur (P1)** nécessitant une intervention immédiate.

### Question 2 : Quels risques y a-t-il à bloquer automatiquement une IP à partir d'un simple compteur ?
**Réponse :**  
Le blocage automatique basé exclusivement sur un seuil quantitatif (ex: 5 requêtes échouées) présente trois risques opérationnels critiques :
1. **Blocage d'utilisateurs légitimes :** Un employé ayant saisi son mot de passe de manière erronée à plusieurs reprises ou une tâche cron dont le secret a expiré verrait son adresse IP bannie, interrompant son travail.
2. **Coupure d'une passerelle partagée (NAT/Proxy) :** Dans les entreprises ou les réseaux universitaires, des centaines d'utilisateurs partagent une seule adresse IP publique sortante. Bloquer cette IP isole l'ensemble du site.
3. **Attaque par déni de service induite :** Un attaquant connaissant la règle de blocage peut volontairement forger des requêtes échouées en utilisant l'adresse IP d'un partenaire, d'un client stratégique ou d'un résolveur DNS pour forcer le SIEM à blacklister un tiers de confiance.

### Question 3 : Comment distinguerez-vous un scan légitime (vulnérabilité management) d'une attaque réelle ?
**Réponse :**  
La différenciation repose sur quatre critères de corrélation :
1. **L'adresse IP source et la liste blanche (*Whitelisting*) :** Les scanners d'audit internes (Qualys, Tenable Nessus, OpenVAS) disposent d'adresses IP fixes préalablement déclarées dans la politique de supervision du SIEM.
2. **Le calendrier opérationnel :** Les campagnes de détection de vulnérabilités sont planifiées à des dates et heures précises (ex. week-ends ou heures non ouvrées) et font l'objet d'un ticket de maintenance validé.
3. **Les signatures d'en-tête (User-Agent) :** Les outils légitimes s'annoncent souvent via des bannières explicites dans les requêtes HTTP ou des paquets de sonde identifiables.
4. **Le comportement vis-à-vis des failles :** Un scanner d'audit se contente de vérifier si un port est ouvert ou si une version logicielle est vulnérable (détection non destructive). Une attaque réelle enchaîne immédiatement avec l'envoi d'un payload d'exploitation (ex. tentative d'injection SQL complète, tentative de drop de Web shell, reverse shell).

### Question 4 : Que se passe-t-il si l'API d'enrichissement (AbuseIPDB, MISP...) est indisponible ?
**Réponse :**  
En cas d'indisponibilité de l'API (rupture de connectivité réseau, panne du service distant, timeout HTTP ou épuisement des quotas journaliers de requêtes) :
* Le script risque de se figer (*freeze*) ou de planter avec une exception non gérée si aucune précaution n'a été prise.
* **Les mécanismes de résilience mis en place dans notre module `enricher.py` :**
  1. **Gestion d'un timeout strict :** La requête réseau est plafonnée à un délai maximal de 8 secondes.
  2. **Mise en cache mémoire locale :** Les adresses IP déjà consultées sont conservées en cache local pour limiter les appels réseau redondants.
  3. **Dégradation gracieuse (*Graceful degradation*) :** En cas d'erreur ou d'échec de réponse de l'API externe, le script bascule automatiquement sur les règles heuristiques internes (enrichissement *Mock* basé sur le volume et la sévérité Wazuh), garantissant que le pipeline continue de générer les rapports et notifications sans aucune interruption.

### Question 5 : Où placeriez-vous la validation humaine dans votre pipeline (auto / semi-auto / manuel) ?
**Réponse :**  
Dans une architecture de sécurité moderne, le cycle de vie de traitement des alertes doit être découpé en trois niveaux :
* **Niveau 1 – 100% Automatique (Triage & Enrichissement) :** La collecte des journaux Wazuh, le parsing, l'agrégation temporelle, le scoring de réputation et l'export des rapports synthétiques doivent être totalement automatisés afin de filtrer le bruit sans solliciter l'analyste.
* **Niveau 2 – Semi-Automatique (Containment & Actions à impact) :** Pour les mesures de remédiation active (bannissement d'une adresse IP sur le pare-feu, isolation réseau d'une machine compromise, suspension temporaire d'un compte), le système doit envoyer une notification d'alerte enrichie avec des boutons d'action (sur Webhook, Slack, Teams ou plateforme SOAR). L'analyste SOC vérifie le contexte en un coup d'œil et clique pour valider l'exécution de l'action.
* **Niveau 3 – Manuel (Forensique & Remédiation globale) :** L'analyse approfondie de binaires suspects, la rétro-ingénierie, la recherche de mouvements latéraux (*threat hunting*) et la refonte des configurations de sécurité restent obligatoirement sous la maîtrise manuelle des ingénieurs cyber.

---

## 8. Conclusion

Ce travail pratique sur l'automatisation et l'enrichissement des alertes Wazuh a permis de concrétiser le passage d'une supervision passive à une **posture de détection active et contextualisée** :
* Nous avons développé un pipeline Python complet et modulaire capable de digérer des flux d'alertes complexes, de regrouper les attaques par corrélation spatio-temporelle et d'extraire les menaces prioritaires.
* L'intégration d'un mécanisme d'enrichissement démontre l'importance capitale de la Threat Intelligence pour hiérarchiser les priorités d'un SOC.
* Enfin, l'émission en temps réel de notifications Webhook et la réflexion sur les limites de l'automatisation soulignent que l'efficacité opérationnelle d'un SOC repose sur une synergie étroite entre des outils automatisés performants et l'esprit critique de l'analyste humain.
