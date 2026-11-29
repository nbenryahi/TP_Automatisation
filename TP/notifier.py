"""
Notifications console et webhook.
"""

import json
from typing import Any

try:
    import requests
except ImportError:
    requests = None
    import urllib.request
    import urllib.error


def notify_console(summary: list[dict[str, Any]], threshold: int = 5) -> None:
    """Affiche les IP dont le nombre d'événements dépasse le seuil."""
    critical = [s for s in summary if s.get("count", 0) >= threshold]

    if not critical:
        print(f"\n[INFO] Aucune IP au-dessus du seuil ({threshold}).")
        return

    print(f"\n=== {len(critical)} IP(s) suspecte(s) – seuil ≥ {threshold} ===")
    print(f"{'IP source':<18} {'Count':>5}  {'Sev':>3}  {'Réputation':<12} {'Score':>5}  Hôtes")
    print("-" * 75)
    for item in critical:
        hosts = ", ".join(item.get("hosts") or []) or "-"
        rep = item.get("reputation", "N/A")
        score = str(item.get("score", "-"))
        print(
            f"{item.get('src_ip', '?'):<18} "
            f"{item.get('count', 0):>5}  "
            f"{item.get('max_severity', 0):>3}  "
            f"{rep:<12} "
            f"{score:>5}  "
            f"{hosts}"
        )
    print()


def notify_webhook(
    summary: list[dict[str, Any]],
    webhook_url: str,
    threshold: int = 5,
) -> None:
    """
    Envoie un POST JSON vers l'URL de test (webhook.site, RequestBin, Slack, etc.).
    """
    critical = [s for s in summary if s.get("count", 0) >= threshold]
    if not critical:
        print("[INFO] Rien à envoyer au webhook.")
        return

    payload = {
        "source": "tp-wazuh-automatisation",
        "threshold": threshold,
        "count_ips": len(critical),
        "ips": [
            {
                "ip": i.get("src_ip"),
                "count": i.get("count"),
                "max_severity": i.get("max_severity"),
                "reputation": i.get("reputation"),
                "score": i.get("score"),
                "hosts": i.get("hosts"),
                "rules": i.get("rules"),
                "period": i.get("period"),
            }
            for i in critical[:25]  # limite de sécurité
        ],
    }

    if requests is not None:
        try:
            resp = requests.post(webhook_url, json=payload, timeout=12)
            resp.raise_for_status()
            print(f"[OK] Webhook envoyé via requests → status {resp.status_code}")
        except requests.RequestException as exc:
            print(f"[ERREUR] Échec envoi webhook : {exc}")
    else:
        try:
            req_data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=req_data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as response:
                print(f"[OK] Webhook envoyé via urllib → status {response.status}")
        except urllib.error.URLError as exc:
            print(f"[ERREUR] Échec envoi webhook : {exc}")
