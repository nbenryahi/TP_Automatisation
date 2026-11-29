#!/usr/bin/env python3
"""
Générateur d'un échantillon riche et volumineux d'alertes Wazuh (alerts_sample.json)
Basé sur votre environnement réel de TP :
  - Agent Linux LINUX_KALI (ID 001, IP 192.168.83.132)
  - Agent Windows WIN_LAB (ID 002, IP 192.168.83.1)
  - Serveurs de production srv-web-01 (ID 003) et srv-db-prod-03 (ID 004)

Couvre une vaste gamme d'attaques réalistes :
  1. Brute-Force SSH massif (multi-utilisateurs, règles 5710, 5503, 2502, 5712, 5720)
  2. Récidive d'attaquant sur plusieurs fenêtres horaires (test de l'agrégation temporelle)
  3. Scan Web applicatif & Injection SQL (règles 31106, 31103, 31101)
  4. Attaque RDP / Logon Failure Windows (EventID 4625, règle 60122)
  5. C2 suspect / Connexion réseau PowerShell Sysmon (EventID 3, règle 100100)
  6. Détection de reconnaissance & scans discrets (faible volume < seuil)
  7. Événements système et FIM locaux sans IP source (robustesse du parser)
"""

import argparse
import json
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path

def generate_wazuh_alerts(target_count=150):
    alerts = []
    alert_counter = 10000

    def make_id():
        nonlocal alert_counter
        alert_counter += 1
        return f"179491{alert_counter}.{random.randint(100000, 999999)}"

    # Horodatage de base
    base_time_h8 = datetime(2026, 11, 24, 8, 5, 0, tzinfo=timezone.utc)
    base_time_h9 = datetime(2026, 11, 24, 9, 10, 0, tzinfo=timezone.utc)
    base_time_h10 = datetime(2026, 11, 24, 10, 0, 0, tzinfo=timezone.utc)

    # -------------------------------------------------------------------------
    # GROUPE 1 : Brute Force SSH Agressif - Attaquant High Risk (203.0.113.45)
    # Plus de 35 tentatives réparties entre 08:05 et 08:50 (sur LINUX_KALI et srv-db-prod-03)
    # -------------------------------------------------------------------------
    ssh_wordlist = [
        "root", "admin", "kali", "test", "oracle", "postgres", "ubuntu",
        "deploy", "guest", "user", "git", "ftpuser", "backup", "support",
        "service", "operator", "sysadmin", "developer", "jenkins", "ansible",
        "mysql", "nagios", "ftp", "mail", "supervisor", "scanner", "manager"
    ]

    for i in range(35):
        t = base_time_h8 + timedelta(seconds=i * 68 + random.randint(1, 10))
        user = ssh_wordlist[i % len(ssh_wordlist)]
        target_agent = {
            "id": "001",
            "name": "LINUX_KALI",
            "ip": "192.168.83.132"
        } if i % 5 != 0 else {
            "id": "004",
            "name": "srv-db-prod-03",
            "ip": "192.168.83.140"
        }

        rule_id = "5710" if i % 4 != 0 else "5503"
        rule_desc = "sshd: Attempt to login using a non-existent user" if rule_id == "5710" else "PAM: User login failed."

        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": rule_id,
                "level": 5,
                "description": rule_desc,
                "groups": ["syslog", "sshd", "authentication_failed"],
                "mitre": {
                    "id": ["T1110.001"],
                    "tactic": ["Credential Access"],
                    "technique": ["Password Guessing"]
                }
            },
            "agent": target_agent,
            "data": {
                "srcip": "203.0.113.45",
                "srcuser": user
            },
            "location": "journald",
            "full_log": f"sshd[{20000+i}]: Failed password for invalid user {user} from 203.0.113.45 port {42000+i} ssh2"
        })

    # Alertes de corrélation Wazuh de niveau élevé pour 203.0.113.45
    for bonus_i, (rid, rlvl, rdesc) in enumerate([
        ("2502", 10, "syslog: User missed the password more than one time"),
        ("2502", 10, "syslog: User missed the password more than one time"),
        ("5712", 10, "sshd: brute force trying to get access to the system."),
        ("5720", 10, "sshd: Multiple authentication failures from same IP.")
    ]):
        t = base_time_h8 + timedelta(minutes=35 + bonus_i * 3)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": rid,
                "level": rlvl,
                "description": rdesc,
                "groups": ["syslog", "sshd", "authentication_failures"],
                "mitre": {
                    "id": ["T1110"],
                    "tactic": ["Credential Access"],
                    "technique": ["Brute Force"]
                }
            },
            "agent": {
                "id": "001",
                "name": "LINUX_KALI",
                "ip": "192.168.83.132"
            },
            "data": {
                "srcip": "203.0.113.45",
                "srcuser": "root"
            },
            "location": "journald"
        })

    # -------------------------------------------------------------------------
    # GROUPE 2 : Récidive de 203.0.113.45 dans la 2ème tranche horaire (09:10 - 09:40)
    # 16 alertes dans la fenêtre suivante
    # -------------------------------------------------------------------------
    for i in range(16):
        t = base_time_h9 + timedelta(seconds=i * 95)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "5710",
                "level": 5,
                "description": "sshd: Attempt to login using a non-existent user",
                "groups": ["syslog", "sshd", "authentication_failed"]
            },
            "agent": {
                "id": "001",
                "name": "LINUX_KALI",
                "ip": "192.168.83.132"
            },
            "data": {
                "srcip": "203.0.113.45",
                "srcuser": f"scanbot_{i}"
            },
            "location": "journald"
        })

    # -------------------------------------------------------------------------
    # GROUPE 3 : Scanner Web vulnérabilités & SQL Injection (45.33.32.156)
    # 28 alertes sur srv-web-01 (09:12 -> 09:48)
    # -------------------------------------------------------------------------
    web_attacks = [
        ("31106", 5, "A web attack returned code 400 (Bad Request).", "/index.php?id=1'"),
        ("31103", 8, "SQL injection attempt.", "/api/search?q=UNION+SELECT+null,username,password+FROM+users--"),
        ("31101", 7, "Path traversal attempt.", "/../../../../etc/passwd"),
        ("31103", 8, "SQL injection attempt.", "/login.php?user=' OR '1'='1"),
        ("31106", 5, "A web attack returned code 404 (Not Found).", "/.env"),
        ("31106", 5, "A web attack returned code 404 (Not Found).", "/wp-admin/install.php"),
        ("31101", 7, "Directory traversal attack detected.", "/static/../../etc/shadow"),
        ("31106", 5, "A web attack returned code 404 (Not Found).", "/.git/config"),
        ("31103", 8, "SQL injection attempt in POST parameter.", "/v1/auth/token"),
    ]

    for i in range(28):
        t = base_time_h9 + timedelta(seconds=i * 72 + random.randint(1, 5))
        rid, rlvl, rdesc, url_path = web_attacks[i % len(web_attacks)]
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": rid,
                "level": rlvl,
                "description": rdesc,
                "groups": ["web", "accesslog", "attack"],
                "mitre": {
                    "id": ["T1190"],
                    "tactic": ["Initial Access"],
                    "technique": ["Exploit Public-Facing Application"]
                }
            },
            "agent": {
                "id": "003",
                "name": "srv-web-01",
                "ip": "192.168.83.135"
            },
            "data": {
                "srcip": "45.33.32.156",
                "url": url_path,
                "protocol": "GET",
                "id": "400"
            },
            "location": "/var/log/nginx/access.log"
        })

    # -------------------------------------------------------------------------
    # GROUPE 4 : Attaquant Windows RDP / SMB (198.51.100.201)
    # 18 alertes sur WIN_LAB (ID 002) entre 09:15 et 09:45
    # -------------------------------------------------------------------------
    win_users = ["Administrator", "nouha", "Guest", "BackupAdmin", "Support", "SQLService", "Admin", "DomainAdmin"]
    for i in range(18):
        t = base_time_h9 + timedelta(seconds=i * 95)
        user = win_users[i % len(win_users)]
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "60122",
                "level": 5,
                "description": f"Windows logon failure: Unknown user name or bad password ({user})",
                "groups": ["windows", "security", "authentication_failed"],
                "mitre": {
                    "id": ["T1110.001"],
                    "tactic": ["Credential Access"],
                    "technique": ["Password Guessing"]
                }
            },
            "agent": {
                "id": "002",
                "name": "WIN_LAB",
                "ip": "192.168.83.1"
            },
            "data": {
                "srcip": "198.51.100.201",
                "srcuser": user,
                "win": {
                    "system": {
                        "eventID": "4625",
                        "channel": "Security",
                        "computer": "Nouhaida-PC"
                    },
                    "eventdata": {
                        "targetUserName": user,
                        "ipAddress": "198.51.100.201",
                        "logonType": "3"
                    }
                }
            },
            "location": "Security"
        })

    # -------------------------------------------------------------------------
    # GROUPE 5 : Sysmon Network Connection C2 sur Windows (185.220.101.5)
    # Règle locale 100100 (PowerShell connexion externe) - 8 alertes
    # -------------------------------------------------------------------------
    for i in range(8):
        t = base_time_h9 + timedelta(minutes=15 + i * 3)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "100100",
                "level": 7,
                "description": "Sysmon - Network connection by PowerShell to 185.220.101.5:443",
                "groups": ["sysmon", "sysmon_event3", "local"],
                "mitre": {
                    "id": ["T1071.001"],
                    "tactic": ["Command and Control"],
                    "technique": ["Web Protocols"]
                }
            },
            "agent": {
                "id": "002",
                "name": "WIN_LAB",
                "ip": "192.168.83.1"
            },
            "data": {
                "srcip": "185.220.101.5",
                "win": {
                    "system": {
                        "eventID": "3",
                        "channel": "Microsoft-Windows-Sysmon/Operational",
                        "computer": "Nouhaida-PC"
                    },
                    "eventdata": {
                        "image": "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe",
                        "destinationIp": "185.220.101.5",
                        "destinationPort": "443",
                        "user": "Nouhaida-PC\\nouha"
                    }
                }
            },
            "location": "Microsoft-Windows-Sysmon/Operational"
        })

    # -------------------------------------------------------------------------
    # GROUPE 6 : Attaques et scans variés (IPs diverses)
    # Permet d'avoir une grande variété d'IPs dans le rapport
    # -------------------------------------------------------------------------
    # Attaquant 82.165.197.1 (7 alertes)
    for i in range(7):
        t = base_time_h10 + timedelta(minutes=2 + i * 2)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "5710",
                "level": 5,
                "description": "sshd: Attempt to login using a non-existent user",
                "groups": ["syslog", "sshd"]
            },
            "agent": {
                "id": "001",
                "name": "LINUX_KALI",
                "ip": "192.168.83.132"
            },
            "data": {
                "srcip": "82.165.197.1",
                "srcuser": f"scanner_{i}"
            },
            "location": "journald"
        })

    # Attaquant 91.240.118.172 (6 alertes)
    for i in range(6):
        t = base_time_h10 + timedelta(minutes=15 + i * 2)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "5710",
                "level": 5,
                "description": "sshd: Attempt to login using a non-existent user",
                "groups": ["syslog", "sshd"]
            },
            "agent": {
                "id": "004",
                "name": "srv-db-prod-03",
                "ip": "192.168.83.140"
            },
            "data": {
                "srcip": "91.240.118.172",
                "srcuser": "postgres"
            },
            "location": "journald"
        })

    # Scans discrets sous le seuil (IPs avec 1, 2 ou 3 événements)
    for ip, count in [
        ("192.0.2.88", 3),
        ("198.51.100.9", 2),
        ("185.190.140.22", 2),
        ("103.205.12.8", 1),
        ("194.26.29.112", 1),
    ]:
        for i in range(count):
            t = base_time_h10 + timedelta(minutes=30 + i * 3)
            alerts.append({
                "id": make_id(),
                "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "rule": {
                    "id": "5710",
                    "level": 5,
                    "description": "sshd: Attempt to login using a non-existent user",
                    "groups": ["syslog", "sshd"]
                },
                "agent": {
                    "id": "001",
                    "name": "LINUX_KALI",
                    "ip": "192.168.83.132"
                },
                "data": {
                    "srcip": ip,
                    "srcuser": "probe"
                },
                "location": "journald"
            })

    # -------------------------------------------------------------------------
    # GROUPE 7 : Événements locaux sans IP source (FIM, Sudo, Process Create)
    # Permet de tester la robustesse face aux données partielles
    # -------------------------------------------------------------------------
    # FIM sur /opt/app/app.conf
    for i in range(3):
        t = base_time_h8 + timedelta(minutes=20 + i * 5)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "550",
                "level": 7,
                "description": "Integrity checksum changed for /opt/app/app.conf",
                "groups": ["ossec", "syscheck"],
                "mitre": {
                    "id": ["T1565.001"],
                    "tactic": ["Impact"],
                    "technique": ["Stored Data Manipulation"]
                }
            },
            "agent": {
                "id": "001",
                "name": "LINUX_KALI",
                "ip": "192.168.83.132"
            },
            "syscheck": {
                "path": "/opt/app/app.conf",
                "event": "modified",
                "mode": "realtime",
                "changed_attributes": ["size", "mtime", "md5", "sha256"]
            },
            "location": "syscheck"
        })

    # Sudo 3 tentatives erronées (règle 5404)
    alerts.append({
        "id": make_id(),
        "timestamp": "2026-11-24T08:42:00.000Z",
        "rule": {
            "id": "5404",
            "level": 10,
            "description": "Three failed attempts to run sudo",
            "groups": ["syslog", "sudo"],
            "mitre": {
                "id": ["T1548.003"],
                "tactic": ["Privilege Escalation"],
                "technique": ["Sudo and Sudo Caching"]
            }
        },
        "agent": {
            "id": "001",
            "name": "LINUX_KALI",
            "ip": "192.168.83.132"
        },
        "data": {
            "dstuser": "root"
        },
        "location": "journald",
        "full_log": "kali : 3 incorrect password attempts ; TTY=pts/0 ; USER=root ; COMMAND=/usr/bin/ls"
    })

    # Sysmon EventID 1 (règle 92031)
    for i in range(2):
        t = base_time_h9 + timedelta(minutes=5 + i * 10)
        alerts.append({
            "id": make_id(),
            "timestamp": t.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "rule": {
                "id": "92031",
                "level": 3,
                "description": "Discovery activity executed",
                "groups": ["windows", "sysmon", "sysmon_process-anomalies"]
            },
            "agent": {
                "id": "002",
                "name": "WIN_LAB",
                "ip": "192.168.83.1"
            },
            "data": {
                "win": {
                    "system": {
                        "eventID": "1",
                        "channel": "Microsoft-Windows-Sysmon/Operational"
                    },
                    "eventdata": {
                        "image": "C:\\Windows\\SysWOW64\\net1.exe",
                        "commandLine": "C:\\WINDOWS\\system32\\net1 user",
                        "currentDirectory": "C:\\Program Files (x86)\\ossec-agent\\"
                    }
                }
            },
            "location": "Microsoft-Windows-Sysmon/Operational"
        })

    # Tri chronologique des alertes
    alerts.sort(key=lambda x: x["timestamp"])
    return alerts

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Générateur de dataset d'alertes Wazuh")
    parser.add_argument("-o", "--output", default="alerts_sample.json", help="Fichier de sortie")
    args = parser.parse_args()

    data = generate_wazuh_alerts()
    out = Path(args.output)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] {len(data)} alertes Wazuh générées avec succès dans {out.resolve()}")
