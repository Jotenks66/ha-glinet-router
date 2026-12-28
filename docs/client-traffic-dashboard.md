# Client Traffic Dashboard

Paste-ready Lovelace dashboard for per-client GL.iNet bandwidth: **stacked** live rates, **stacked** daily usage, and share pies. New clients appear automatically.

Source file: [`ha-dashboards/client-traffic-dashboard.yaml`](../ha-dashboards/client-traffic-dashboard.yaml)

## Prerequisites

1. Integration build with per-client traffic sensors including **Daily download** / **Daily upload**.
2. HACS: [Auto-entities](https://github.com/thomasloven/lovelace-auto-entities)
3. Browser refresh after installing the card.

## Install the view

1. Open a Lovelace dashboard → **⋮ → Raw configuration editor**
2. Copy the view block starting at `- title: Client traffic` into your `views:` list  
   **or** create a new dashboard and paste the full file
3. Save, then **hard-refresh** the browser (Ctrl/Cmd+Shift+R)
4. Open **Client traffic**

## What you get

| Card | Behaviour |
| --- | --- |
| Download / upload rate (6h) | Built-in history graph, all clients |
| Download / upload rate now | Top clients with `friendly` B/KB/MB/s |
| Daily download / upload (24h) | History since midnight counters started |
| Daily totals lists | `friendly` attribute (B / KB / MB / GB) |

Entity IDs matched automatically:

- `sensor.*_download_rate` / `sensor.*_upload_rate`
- `sensor.*_daily_download` / `sensor.*_daily_upload`

WAN aggregate sensors (`*wan*`) are excluded from client rate cards.

## Sorted lists view (recommended for Server dashboard)

Append [`ha-dashboards/client-traffic-lists-view.yaml`](../ha-dashboards/client-traffic-lists-view.yaml) as another view under your existing dashboard `views:`.

Shows four auto-entities lists, highest first:

- Download now / Upload now
- Daily download / Daily upload

Values use the `friendly` attribute (B / KB / MB / GB).

## Optional ApexCharts

Avoid `auto-entities` → ApexCharts multi-series (often stuck on Loading). For a short hardcoded pie/stack, see [`ha-dashboards/client-traffic-apex-optional.yaml`](../ha-dashboards/client-traffic-apex-optional.yaml).

## Related Pages

- [Client Traffic](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/client-traffic) — Sensor reference and daily counter behaviour.
