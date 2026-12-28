# System Sensors (Core)

The integration exposes system status sensors that are always available regardless of optional feature selection.

## Router Diagnostics

| Entity | Source | Notes |
| --- | --- | --- |
| **CPU temperature** | `system/get_status` | Diagnostic sensor, in °C. Available when supported by the router. |
| **Load avg (1m)** | `system/get_status` | Diagnostic sensor. Dimensionless, so it has no unit; reported to two decimal places. **Disabled by default.** |
| **Load avg (5m)** | `system/get_status` | Diagnostic sensor. Dimensionless. **Disabled by default.** |
| **Load avg (15m)** | `system/get_status` | Diagnostic sensor. Dimensionless. **Disabled by default.** |
| **Memory usage** | `system/get_status` | Percentage (`%`), calculated from total/free memory and rounded to two decimal places (the sensor's suggested display precision). Total and free bytes are exposed as attributes. |
| **Flash usage** | `system/get_status` | Percentage (`%`), calculated from total/free flash and rounded to two decimal places. |
| **Uptime** | `system/get_status` | Timestamp sensor. |
| **Fan speed** | `fan/get_status` | Diagnostic sensor showing current fan RPM, with `running` and `temperature_threshold` attributes. Available on routers with a fan. |
| **Fan threshold temperature** | `fan/get_config` | Diagnostic sensor showing the current fan temperature threshold. Available on routers with a fan. |

> Load averages and memory/flash usage are diagnostic sensors with a
> `measurement` state class, so Home Assistant keeps long-term statistics for
> them. The load averages are disabled by default because they change on every
> poll; enable them from the entity settings when you are investigating load.

## Internet and Traffic

| Entity | Source | Notes |
| --- | --- | --- |
| **WAN status (per interface)** | `kmwan/get_status` | One sensor per detected WAN interface (e.g., Ethernet 1, Ethernet 2, Repeater, Cellular, Tethering). Reports `Up`, `Down`, or `Unknown`. Specific interfaces and protocols (IPv4/IPv6) can be configured via the **WAN Status Monitors** option in the options flow. |
| **Connected clients** | `clients/get_list`, filtered on `online` | Count of currently online tracked clients. Unitless: Home Assistant has no unit for a count, and giving it one would break its long-term statistics. |
| **WAN download rate** | `clients/get_list` → sum of `rx` | Sum of current download rates across all online clients reported by the router. |
| **WAN upload rate** | `clients/get_list` → sum of `tx` | Sum of current upload rates across all online clients reported by the router. |
| **WAN total download** | `clients/get_list` → sum of `total_rx` | Sum of cumulative download counters across all online clients. |
| **WAN total upload** | `clients/get_list` → sum of `total_tx` | Sum of cumulative upload counters across all online clients. |

## Client Bandwidth

Every online client reported by `clients/get_list` gets its own device with bandwidth sensors. This does **not** require **Discover unknown devices** (that option only gates device trackers and access-control entities). Values come directly from the client list — there is no separate traffic endpoint and no client-side rate estimation from byte deltas.

| Entity | Source field | Notes |
| --- | --- | --- |
| **Download rate** | `rx` | Current download bandwidth in B/s. `friendly` attribute shows KB/s·MB/s as needed. |
| **Upload rate** | `tx` | Current upload bandwidth in B/s. Same. |
| **Total download** | `total_rx` | Cumulative download in bytes (`TOTAL_INCREASING`). |
| **Total upload** | `total_tx` | Cumulative upload in bytes (`TOTAL_INCREASING`). |
| **Daily download** | derived | Bytes since local midnight (`TOTAL`, resets daily). |
| **Daily upload** | derived | Bytes since local midnight (`TOTAL`, resets daily). |
| **IP address** | `ip` | Current IP address of the client (diagnostic). |
| **Connection** | `type` | How the client is connected, e.g. `LAN` or `5GHz` (diagnostic). |
| **Download limit** / **Upload limit** | `limit_rx` / `limit_tx` | Speed limit in KiB/s, `0` for none (diagnostic). **Disabled by default.** |
| **Online since** | `online_time` | GL.iNet does not document this field; shown only when it is a valid date (diagnostic). **Disabled by default.** |

Each sensor is created the first time the router sends its source field for that client, so what you
get depends on your model and firmware. No configuration or restart is needed. Total and daily
counters are rounded to the nearest kilobyte so the recorder stores a row only when the value
meaningfully changes.

Sensors registered before 1.7.0 keep their entity ID and history: their old unique IDs are migrated
when the integration starts.

For stacked charts and pies, see [Client Traffic Dashboard](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/client-traffic-dashboard).

## Related Pages

- [Client Traffic](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/client-traffic) — Daily Utility Meters and download/upload share pie charts.
- [Entity Reference parent page](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/entities)
- [Switches](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/core-switches) — WiFi and LED core switches.
- [Binary Sensors](https://github.com/vithurshanselvarajah/ha-glinet-router/wiki/core-binary-sensors) — Fan status, repeater, and parental override sensors.
