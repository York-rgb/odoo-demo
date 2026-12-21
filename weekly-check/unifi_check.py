#!/usr/bin/env python3
"""UniFi weekly device check via the official Site Manager API (api.ui.com).

Reads the API key from UNIFI_API_KEY. In a Claude cloud session the key is
injected by the network proxy, so any placeholder value works there.

Output: JSON on stdout with every console (host), site and device, plus a
list of problems (offline devices, pending firmware updates, low-battery
UniFi Protect sensors when --protect is given).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.ui.com"
LOW_BATTERY = int(os.environ.get("LOW_BATTERY_PERCENT", "30"))


def get(path, params=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "X-API-Key": os.environ.get("UNIFI_API_KEY", "placeholder"),
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def get_all(path):
    items, token = [], None
    while True:
        params = {"pageSize": 100}
        if token:
            params["nextToken"] = token
        body = get(path, params)
        items.extend(body.get("data") or [])
        token = body.get("nextToken")
        if not token:
            return items


def protect_sensors(host_id):
    """Best effort: Protect integration API through the cloud connector."""
    try:
        body = get(f"/v1/connector/consoles/{host_id}/proxy/protect/integration/v1/sensors")
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}"}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}
    return body if isinstance(body, list) else body.get("data", body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--protect", action="store_true",
                    help="also read UniFi Protect sensor batteries via the connector")
    args = ap.parse_args()

    try:
        hosts = get_all("/v1/hosts")
        sites = get_all("/v1/sites")
        device_groups = get_all("/v1/devices")
    except urllib.error.HTTPError as e:
        print(json.dumps({"error": f"HTTP {e.code}", "body": e.read().decode(errors="replace")[:500]}))
        return 1

    host_names = {}
    for h in hosts:
        rs = h.get("reportedState") or {}
        host_names[h.get("id")] = rs.get("name") or rs.get("hostname") or h.get("id")

    problems, devices = [], []
    for g in device_groups:
        host = g.get("hostName") or host_names.get(g.get("hostId"))
        for d in g.get("devices") or []:
            row = {
                "host": host,
                "name": d.get("name"),
                "model": d.get("model") or d.get("shortname"),
                "productLine": d.get("productLine"),
                "status": d.get("status"),
                "version": d.get("version"),
                "updateAvailable": d.get("updateAvailable"),
                "ip": d.get("ip"),
                "mac": d.get("mac"),
            }
            devices.append(row)
            if (d.get("status") or "").lower() != "online":
                problems.append({"type": "offline", **row})
            elif d.get("updateAvailable"):
                problems.append({"type": "firmware_update", **row})

    site_rows = []
    for s in sites:
        meta = s.get("meta") or {}
        counts = (s.get("statistics") or {}).get("counts") or {}
        site_rows.append({
            "host": host_names.get(s.get("hostId")),
            "site": meta.get("desc") or meta.get("name"),
            "counts": counts,
        })

    sensors = {}
    if args.protect:
        for h in hosts:
            res = protect_sensors(h.get("id"))
            sensors[host_names.get(h.get("id"))] = res
            if isinstance(res, list):
                for s in res:
                    bat = (s.get("batteryStatus") or {})
                    pct = bat.get("percentage")
                    if bat.get("isLow") or (pct is not None and pct <= LOW_BATTERY):
                        problems.append({"type": "low_battery", "host": host_names.get(h.get("id")),
                                         "name": s.get("name"), "battery": pct})

    print(json.dumps({
        "hosts": len(hosts), "sites": site_rows, "deviceCount": len(devices),
        "devices": devices, "protectSensors": sensors, "problems": problems,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
