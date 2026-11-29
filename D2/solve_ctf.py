#!/usr/bin/env python3
"""
Solution automatisée pour Devoir 2 (CTF Wazuh Alerts)
Reconstitue la Kill Chain de l'attaque ciblée et extrait le drapeau (Flag).
Auteur : Benryahi Nouhaida - EST Tétouan
"""

import base64
import json
import re
from pathlib import Path

def solve_ctf(alerts_file="wazuh_alerts_advanced_ctf.json"):
    path = Path(alerts_file)
    if not path.exists():
        path = Path(__file__).parent / alerts_file

    print(f"[+] Chargement des alertes CTF depuis : {path}")
    alerts = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                alerts.append(json.loads(line))

    print(f"[+] {len(alerts)} alertes analysées.")

    pieces = {}
    details = []

    for a in alerts:
        rid = str(a.get("rule", {}).get("id"))
        full_log = a.get("full_log", "")
        data = a.get("data", {})
        ts = a.get("timestamp", "")
        agent = a.get("agent", {}).get("name", "")

        # 1. Étape 1 : Téléchargement du malware (Rule 100210)
        if rid == "100210" and "/tmp/.cache_" in full_log:
            m = re.search(r'/tmp/\.cache_([A-Za-z0-9_-]+)', full_log)
            if m:
                p = m.group(1)
                pieces[1] = p
                details.append((1, ts, agent, "Téléchargement Payload (curl)", full_log, p))

        # 2. Étape 2 : Exécution initiale furtive (Rule 100200)
        elif rid == "100200" and "--stage" in full_log:
            m = re.search(r'--stage\s+([A-Za-z0-9_-]+)', full_log)
            if m:
                p = m.group(1)
                pieces[2] = p
                details.append((2, ts, agent, "Exécution processus (--stage)", full_log, p))

        # 3. Étape 3 : Persistance Cron (Rule 100220)
        elif rid == "100220" and "--beacon" in full_log:
            m = re.search(r'--beacon\s+([A-Za-z0-9_-]+)', full_log)
            if m:
                p = m.group(1)
                pieces[3] = p
                details.append((3, ts, agent, "Persistance Cron (--beacon)", full_log, p))

        # 4. Étape 4 : Communication C2 sortante (Rule 100230)
        elif rid == "100230" and "beacon data:" in full_log:
            m = re.search(r'beacon data:\s*([A-Za-z0-9_-]+)', full_log)
            if m:
                p = m.group(1)
                pieces[4] = p
                details.append((4, ts, agent, "Communication C2 (UFW Allow)", full_log, p))

        # 5. Étape 5 : Évasion & FIM - Fichier système caché (Rule 550)
        elif rid == "550" and ".systemd-" in full_log:
            m = re.search(r'\.systemd-([A-Za-z0-9_-]+)', full_log)
            if m:
                p = m.group(1)
                pieces[5] = p
                details.append((5, ts, agent, "Fichier furtif FIM (/var/tmp)", full_log, p))

    print("\n" + "=" * 78)
    print(" RECONSTITUTION DE LA CYBER KILL CHAIN (DEVOIR 2)")
    print("=" * 78)
    for step, ts, ag, name, log_msg, piece in details:
        print(f"[*] Étape {step} [{ts}] sur {ag} :")
        print(f"    Action  : {name}")
        print(f"    Log     : {log_msg[:90]}...")
        print(f"    Fragment: {piece}\n")

    concatenated = "".join(pieces[s] for s in sorted(pieces))
    print("-" * 78)
    print(f"[+] Chaîne Base64 assemblée : {concatenated}")
    
    flag = base64.b64decode(concatenated).decode("utf-8")
    print(f"\n[🏆] FLAG CTF DÉCOUVERT : {flag}")
    print("=" * 78)

    # Sauvegarde du flag
    flag_file = Path(__file__).parent / "FLAG.txt"
    flag_file.write_text(flag + "\n", encoding="utf-8")
    print(f"[+] Flag sauvegardé dans : {flag_file}")
    return flag

if __name__ == "__main__":
    solve_ctf()
