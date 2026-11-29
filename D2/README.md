# Devoir 2 – Challenge CTF : Détection & Extraction Automatisée du Flag

**Année universitaire :** 2026–2027 – EST Tétouan  
**Étudiante :** Benryahi Nouhaida  
**Module :** Automatisation et enrichissement des alertes (SOC & SIEM)  

---

## 🎯 Contexte du Challenge CTF

Le professeur a dissimulé une véritable cyberattaque avancée (type APT) au milieu d'un flux de **1 117 alertes Wazuh** (`wazuh_alerts_advanced_ctf.json`). 

Pour piéger les analyses simplistes par expressions régulières, plusieurs **faux drapeaux** (*fake flags*) ont été disséminés dans le flux (`echo ZmFrZV9mbGFn | base64 -d | bash`). 

Le véritable drapeau (Flag) a été découpé et dispersé le long des **5 étapes successives de la Cyber Kill Chain** de l'attaquant. L'objectif est d'automatiser son extraction via un script Python : **`automation -> flag`**.

---

## 🔍 Reconstitution de la Cyber Kill Chain

Le script d'automatisation [`solve_ctf.py`](solve_ctf.py) filtre et corrèle chronologiquement les étapes de l'attaque :

| Étape Kill Chain | Horodatage (UTC) | Machine | Règle Wazuh | Description de l'événement | Fragment extrait |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **1. Téléchargement Malware** | 2026-11-22 02:55:18 | `web-prod-01` | **100210** (Lvl 12) | Commande `curl` téléchargeant `/tmp/.cache_V2F6dWh7NHV` depuis `198.51.100.44` | `V2F6dWh7NHV` |
| **2. Exécution du Processus** | 2026-11-22 03:02:41 | `web-prod-01` | **100200** (Lvl 12) | Exécution du binaire avec argument `--stage 0MG00dDNkXz --daemon` | `0MG00dDNkXz` |
| **3. Persistance Système** | 2026-11-22 03:11:05 | `web-prod-01` | **100220** (Lvl 10) | Nouvelle tâche cron `*/15 * * * *` avec paramètre `--beacon NucjFjaG0zb` | `NucjFjaG0zb` |
| **4. Communication C2** | 2026-11-22 03:18:22 | `fw-edge-05` | **100230** (Lvl 12) | Flux UFW sortant vers `198.51.100.44:443` portant le beacon `nRfbTRzdDNy` | `nRfbTRzdDNy` |
| **5. Évasion & FIM** | 2026-11-22 03:25:09 | `web-prod-01` | **550** (Lvl 7) | Création d'un fichier système caché FIM `/var/tmp/.systemd-XzIwMjZ9` | `XzIwMjZ9` |

---

## 🧩 Assemblage et Décodage du Flag

En assemblant les 5 fragments dans l'ordre chronologique de l'attaque :

$$\text{Chaîne Base64} = \mathbf{V2F6dWh7NHV} + \mathbf{0MG00dDNkXz} + \mathbf{NucjFjaG0zb} + \mathbf{nRfbTRzdDNy} + \mathbf{XzIwMjZ9}$$

$$\text{Chaîne complète} = \mathbf{V2F6dWh7NHV0MG00dDNkXzNucjFjaG0zbnRfbTRzdDNyXzIwMjZ9}$$

En décodant cette chaîne Base64 en UTF-8 :

$$\mathbf{FLAG = Wazuh\{4ut0m4t3d\_3nr1chm3nt\_m4st3r\_2026\}}$$

---

## 💻 Exécution Automatisée

Pour exécuter le script et vérifier le drapeau en une seule commande :

```bash
python D2/solve_ctf.py
```

### Sortie obtenue :
```text
[+] Chargement des alertes CTF depuis : D2/wazuh_alerts_advanced_ctf.json
[+] 1117 alertes analysées.

==============================================================================
 RECONSTITUTION DE LA CYBER KILL CHAIN (DEVOIR 2)
==============================================================================
[*] Étape 1 [2026-11-22T02:55:18.480+0000] sur web-prod-01 :
    Action  : Téléchargement Payload (curl)
    Fragment: V2F6dWh7NHV

[*] Étape 2 [2026-11-22T03:02:41.685+0000] sur web-prod-01 :
    Action  : Exécution processus (--stage)
    Fragment: 0MG00dDNkXz

[*] Étape 3 [2026-11-22T03:11:05.561+0000] sur web-prod-01 :
    Action  : Persistance Cron (--beacon)
    Fragment: NucjFjaG0zb

[*] Étape 4 [2026-11-22T03:18:22.662+0000] sur fw-edge-05 :
    Action  : Communication C2 (UFW Allow)
    Fragment: nRfbTRzdDNy

[*] Étape 5 [2026-11-22T03:25:09.715+0000] sur web-prod-01 :
    Action  : Fichier furtif FIM (/var/tmp)
    Fragment: XzIwMjZ9

------------------------------------------------------------------------------
[+] Chaîne Base64 assemblée : V2F6dWh7NHV0MG00dDNkXzNucjFjaG0zbnRfbTRzdDNyXzIwMjZ9

[🏆] FLAG CTF DÉCOUVERT : Wazuh{4ut0m4t3d_3nr1chm3nt_m4st3r_2026}
==============================================================================
[+] Flag sauvegardé dans : D2/FLAG.txt
```

Le résultat est automatiquement sauvegardé dans [`D2/FLAG.txt`](FLAG.txt).
