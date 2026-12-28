# Client Traffic

Per-client download/upload rates and totals come from `clients/get_list`. Daily counters are computed by the integration (local midnight reset). Charts use a paste-ready Lovelace dashboard — no per-device Utility Meters required.

## What the integration exposes

For **every online client** the router reports:

| Sensor | Meaning | Native unit | Notes |
| --- | --- | --- | --- |
| **Download rate** | Live download (`rx`) | B/s | `friendly` attribute shows KB/s·MB/s automatically |
| **Upload rate** | Live upload (`tx`) | B/s | Same |
| **Total download** | Lifetime download (`total_rx`) | B | Same |
| **Total upload** | Lifetime upload (`total_tx`) | B | Same |
| **Daily download** | Since local midnight | B | Resets at midnight; auto for every client |
| **Daily upload** | Since local midnight | B | Resets at midnight; auto for every client |
| **IP address** | Current IP | — | Diagnostic |
| **Connection** | `LAN`, `5GHz`, ... | — | Diagnostic |
| **Download / Upload limit** | Speed limit, `0` for none | KiB/s | Diagnostic, disabled by default |
| **Online since** | Reported online time | — | Diagnostic, disabled by default |

Sensors are created automatically, the first time the router sends the matching field for a client.

Native values stay in **B / B/s** so stacked charts can sum clients correctly. The `friendly` attribute (and dashboard axis formatters) show **B / KB / MB / GB** depending on magnitude.

> [!NOTE]
> Bandwidth sensors are always registered for online clients. **Discover unknown devices** only controls device trackers and access-control entities.

## Charts dashboard

Paste-ready Lovelace view with:

- Stacked area charts (each client stacked; top edge = total)
- Separate download / upload pies (live + today)
- Auto-discovery of new clients (no device list)

See [Client Traffic Dashboard](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/client-traffic-dashboard).

YAML:

- [`ha-dashboards/client-traffic-dashboard.yaml`](../ha-dashboards/client-traffic-dashboard.yaml)

Requires HACS **ApexCharts Card** and **Auto-entities**.

## How daily counters work

1. On each poll, the integration reads lifetime `total_rx` / `total_tx`.
2. It subtracts a per-client baseline stored in Home Assistant (`.storage`).
3. At local midnight (first poll of the new day), baselines are re-anchored so daily sensors restart at 0.

No Utility Meter helpers are required for the dashboard pies or stacks.

## Related Pages

- [Client Traffic Dashboard](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/client-traffic-dashboard) — Install the charts view.
- [System Sensors](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/system-sensors) — Router and client bandwidth sensor reference.
- [Device Trackers](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/device-trackers) — How presence tracking differs from traffic sensors.
