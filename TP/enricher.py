"""
Module d'enrichissement des alertes Wazuh.
Supporte :
  1. Enrichissement Mock (calcul d'un score de risque et réputation basé sur les métriques)
  2. Enrichissement réel via API Threat Intelligence (AbuseIPDB) avec gestion de cache
"""

import os
from typing import Any

# Cache mémoire pour éviter les requêtes répétées et respecter les rate limits
_ABUSEIPDB_CACHE: dict[str, dict] = {}


def enrich_mock(summary: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Ajoute un score de réputation fictif et une classification de risque (Partie 7.1 du TP).
    Logique :
      - count >= 20 ou max_severity >= 10 : high_risk (score 90)
      - count >= 5 ou max_severity >= 7   : suspicious (score 60)
      - sinon                             : low (score 20)
    """
    for item in summary:
        count = item.get("count", 0)
        sev = item.get("max_severity", 0)

        if count >= 20 or sev >= 10:
            item["reputation"] = "high_risk"
            item["score"] = 90
        elif count >= 5 or sev >= 7:
            item["reputation"] = "suspicious"
            item["score"] = 60
        else:
            item["reputation"] = "low"
            item["score"] = 20

        item["enriched"] = True
    return summary


def check_abuseipdb(ip: str, api_key: str | None = None) -> dict[str, Any]:
    """
    Interroge l'API AbuseIPDB (v2/check) pour obtenir le score de réputation réel d'une IP.
    Utilise un cache en mémoire pour éviter d'épuiser le quota gratuit (1000 req/jour).
    """
    # Vérification du cache
    if ip in _ABUSEIPDB_CACHE:
        return _ABUSEIPDB_CACHE[ip]

    # Vérification de la clé API
    key = api_key or os.getenv("ABUSEIPDB_KEY")
    if not key:
        return {"error": "no_key", "abuse_score": None, "country": "N/A"}

    # Tentative d'import de requests ou fallback urllib
    try:
        import requests
        headers = {"Key": key, "Accept": "application/json"}
        params = {"ipAddress": ip, "maxAgeInDays": 90}
        resp = requests.get(
            "https://api.abuseipdb.com/api/v2/check",
            headers=headers,
            params=params,
            timeout=8,
        )
        if resp.status_code == 200:
            data = resp.json().get("data", {})
            result = {
                "abuse_score": data.get("abuseConfidenceScore"),
                "country": data.get("countryCode"),
                "total_reports": data.get("totalReports"),
                "domain": data.get("domain"),
                "usage_type": data.get("usageType"),
            }
            _ABUSEIPDB_CACHE[ip] = result
            return result
        return {"error": resp.status_code, "abuse_score": None}
    except Exception as exc:
        return {"error": str(exc), "abuse_score": None}


def enrich_summary(
    summary: list[dict[str, Any]],
    mode: str = "mock",
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    """
    Point d'entrée pour l'enrichissement d'un résumé d'alertes.
    mode : 'mock' | 'abuseipdb' | 'hybrid'
    """
    # 1. Base Mock
    summary = enrich_mock(summary)

    # 2. Enrichissement externe si demandé
    if mode in ("abuseipdb", "hybrid"):
        for item in summary:
            ip = item.get("src_ip")
            if not ip:
                continue
            ti_data = check_abuseipdb(ip, api_key=api_key)
            item["ti"] = ti_data
            if ti_data.get("abuse_score") is not None:
                item["score"] = ti_data["abuse_score"]
                item["country"] = ti_data.get("country")
                if item["score"] >= 75:
                    item["reputation"] = "high_risk"
                elif item["score"] >= 25:
                    item["reputation"] = "suspicious"
                else:
                    item["reputation"] = "low"

    return summary
