"""Client traffic sensors, driven through Home Assistant's real registries."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.glinet_router.const import DOMAIN
from custom_components.glinet_router.coordinator import GLinetHub
from custom_components.glinet_router.entities import sensor as sensor_platform
from custom_components.glinet_router.entities.sensor_descriptions import (
    CLIENT_BANDWIDTH_SENSORS,
    CLIENT_DIAGNOSTIC_SENSORS,
)
from custom_components.glinet_router.models import ClientDeviceInfo

ROUTER_MAC = "00:11:22:33:44:55"
PHONE = "aa:bb:cc:dd:ee:ff"
LEGACY = f"glinet_client_sensor/{PHONE}"
CURRENT = f"uid/client/{PHONE}"


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=ROUTER_MAC,
        data={"host": "http://router", "username": "root", "password": "secret"},
        options={"add_all_devices": False, "enabled_features": [], "consider_home": 0},
    )
    config_entry.add_to_hass(hass)
    return config_entry


@pytest.fixture
def hub(hass: HomeAssistant, entry: MockConfigEntry, monkeypatch: pytest.MonkeyPatch) -> GLinetHub:
    monkeypatch.setattr(GLinetHub, "_register_periodic_cleanup", lambda self: None)
    router = GLinetHub(hass, entry)
    router._late_init_complete = True
    router._factory_mac = ROUTER_MAC
    router._sw_version = "4.7.19"
    router._api = AsyncMock()
    return router


def _register(
    hass: HomeAssistant, entry: MockConfigEntry, unique_id: str, object_id: str, **kwargs: Any
) -> er.RegistryEntry:
    return er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        unique_id,
        config_entry=entry,
        object_id_base=object_id,
        **kwargs,
    )


async def _poll(hub: GLinetHub, clients: dict[str, dict[str, Any]]) -> None:
    hub._invoke_api = AsyncMock(side_effect=[clients, {"clients": list(clients.values())}])
    await hub.fetch_connected_devices()


async def test_legacy_sensors_take_their_entity_id_back(
    hass: HomeAssistant, entry: MockConfigEntry, hub: GLinetHub
) -> None:
    registry = er.async_get(hass)
    legacy = _register(hass, entry, f"{LEGACY}/rx_rate", "phone_download_rate")
    duplicate = _register(
        hass,
        entry,
        f"{CURRENT}/rx_rate",
        "phone_download_rate",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )
    router_total = _register(
        hass, entry, f"glinet_sensor/{ROUTER_MAC}/wan_download_rate", "router_wan_download_rate"
    )
    assert duplicate.entity_id == f"{legacy.entity_id}_2"

    await hub.async_initialize_hub()

    assert registry.async_get(duplicate.entity_id) is None
    assert registry.async_get_entity_id("sensor", DOMAIN, f"{CURRENT}/rx_rate") == legacy.entity_id
    assert (
        registry.async_get_entity_id("sensor", DOMAIN, f"uid/{ROUTER_MAC}/wan_download_rate")
        == router_total.entity_id
    )

    # A second start has nothing left to migrate.
    before = dict(registry.entities)
    await hub.async_initialize_hub()
    assert dict(registry.entities) == before


async def test_only_integration_disabled_rates_are_enabled(
    hass: HomeAssistant, entry: MockConfigEntry, hub: GLinetHub
) -> None:
    registry = er.async_get(hass)
    by_integration = _register(
        hass,
        entry,
        f"{CURRENT}/rx_rate",
        "phone_download_rate",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )
    by_user = _register(
        hass,
        entry,
        f"{CURRENT}/tx_rate",
        "phone_upload_rate",
        disabled_by=er.RegistryEntryDisabler.USER,
    )

    optional = _register(
        hass,
        entry,
        f"{CURRENT}/limit_rx",
        "phone_download_limit",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )

    await hub.async_initialize_hub()

    assert registry.async_get(optional.entity_id).disabled_by is not None
    assert registry.async_get(by_integration.entity_id).disabled_by is None
    assert registry.async_get(by_user.entity_id).disabled_by is er.RegistryEntryDisabler.USER


async def test_own_traffic_device_does_not_make_a_client_known(
    hass: HomeAssistant, entry: MockConfigEntry, hub: GLinetHub
) -> None:
    """Traffic sensors create a device, which must not bypass discovery being off."""
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, connections={(dr.CONNECTION_NETWORK_MAC, PHONE)}
    )

    await _poll(hub, {PHONE: {"mac": PHONE, "online": True, "total_rx": 10, "total_tx": 20}})

    assert hub.tracked_devices == {}
    assert set(hub.traffic_clients) == {PHONE}


async def test_sensors_follow_the_fields_the_router_reports(
    hass: HomeAssistant, entry: MockConfigEntry, hub: GLinetHub
) -> None:
    entry.runtime_data = hub
    added: list[Any] = []
    await sensor_platform.async_setup_entry(hass, entry, lambda new, *_: added.extend(new))
    added.clear()

    # The client only appears after setup, with discovery off.
    client = {"mac": PHONE, "online": True, "rx": 5, "total_rx": 1024, "ip": "", "tx": None}
    await _poll(hub, {PHONE: client})
    await hass.async_block_till_done()
    assert {sensor.entity_description.key for sensor in added} == {
        "rx_rate",
        "total_rx",
        "daily_rx",
    }
    assert added[0].unique_id == f"{CURRENT}/rx_rate"

    # Unchanged fields add nothing; newly reported ones add only their sensor.
    added.clear()
    await _poll(hub, {PHONE: client})
    await hass.async_block_till_done()
    assert added == []
    await _poll(hub, {PHONE: client | {"type": 1, "unheard_of": 1}})
    await hass.async_block_till_done()
    assert [sensor.entity_description.key for sensor in added] == ["connection"]
    assert added[0].native_value == "5GHz"


async def test_optional_fields_are_parsed(hub: GLinetHub) -> None:
    client = {
        "mac": PHONE,
        "online": True,
        "type": 99,
        "limit_rx": "512.5",
        "limit_tx": 0,
        "online_time": "1700000000",
    }
    await _poll(hub, {PHONE: client})
    device = hub.traffic_clients[PHONE]
    values = {
        description.key: description.value_fn(device) for description in CLIENT_DIAGNOSTIC_SENSORS
    }
    assert values == {
        "ip_address": None,
        "connection": None,
        "limit_rx": 512.5,
        "limit_tx": 0,
        "online_since": datetime(2023, 11, 14, 22, 13, 20, tzinfo=UTC),
    }

    # Not a date, so do not show one.
    await _poll(hub, {PHONE: client | {"online_time": 3600, "limit_rx": "n/a"}})
    assert device.online_since is None
    assert device.limit_rx is None


def test_cleanup_recognises_every_client_sensor() -> None:
    """A key missing here would be deleted at each start with discovery off."""
    keys = {d.key for d in CLIENT_BANDWIDTH_SENSORS + CLIENT_DIAGNOSTIC_SENSORS}
    assert keys == GLinetHub._CLIENT_TRAFFIC_SENSOR_KEYS


async def test_tracked_client_offline_at_startup_still_gets_traffic_state(hub: GLinetHub) -> None:
    hub._devices = {PHONE: ClientDeviceInfo(PHONE, "Phone")}

    await _poll(hub, {})
    assert hub.traffic_clients[PHONE] is hub._devices[PHONE]
    assert hub.traffic_clients[PHONE].daily_rx is None

    # Its lifetime total must become the baseline, not today's usage.
    await _poll(hub, {PHONE: {"mac": PHONE, "online": True, "total_rx": 5000, "total_tx": 7000}})
    assert hub.traffic_clients[PHONE].daily_rx == 0
    await _poll(hub, {PHONE: {"mac": PHONE, "online": True, "total_rx": 5600, "total_tx": 7000}})
    assert hub.traffic_clients[PHONE].daily_rx == 600


async def test_untracked_client_going_offline_stops_reporting_a_rate(hub: GLinetHub) -> None:
    await _poll(hub, {PHONE: {"mac": PHONE, "online": True, "rx": 900, "tx": 80}})
    assert hub.traffic_clients[PHONE].rx_rate == 900

    await _poll(hub, {})
    assert hub.traffic_clients[PHONE].rx_rate == 0


async def test_router_counter_reset_restarts_the_daily_total(hub: GLinetHub) -> None:
    for total in (5000, 100):
        await _poll(
            hub, {PHONE: {"mac": PHONE, "online": True, "total_rx": total, "total_tx": total}}
        )
    assert hub.traffic_clients[PHONE].daily_rx == 0
    assert hub.traffic_clients[PHONE].daily_tx == 0


async def test_daily_baselines_survive_a_restart(
    hass: HomeAssistant, entry: MockConfigEntry, hub: GLinetHub
) -> None:
    await hub._async_save_daily_baselines()  # Nothing loaded yet: must be a no-op.
    await hub._async_load_daily_baselines()
    await _poll(hub, {PHONE: {"mac": PHONE, "online": True, "total_rx": 1000, "total_tx": 1000}})
    await hass.async_block_till_done()

    restarted = GLinetHub(hass, entry)
    restarted._api = AsyncMock()
    await restarted._async_load_daily_baselines()
    await _poll(
        restarted, {PHONE: {"mac": PHONE, "online": True, "total_rx": 1500, "total_tx": 1000}}
    )

    assert restarted.traffic_clients[PHONE].daily_rx == 500


async def test_upgrade_restores_the_dashboard_entities(
    hass: HomeAssistant, entry: MockConfigEntry, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Load a real entry whose registry holds both 1.6.x and stock 1.7.0 sensors."""
    other = "11:22:33:44:55:66"
    clients = {
        PHONE: {"mac": PHONE, "name": "Phone", "online": True, "rx": 2048, "total_rx": 4096},
        other: {"mac": other, "name": "Laptop", "online": True, "rx": 10, "total_rx": 2048},
    }
    _register(hass, entry, f"{LEGACY}/rx_rate", "phone_download_rate")
    _register(hass, entry, f"{LEGACY}/daily_rx", "phone_daily_download")
    _register(
        hass,
        entry,
        f"{CURRENT}/rx_rate",
        "phone_download_rate",
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )

    async def load_router_info(self: GLinetHub) -> None:
        self._factory_mac = ROUTER_MAC
        self._sw_version = "4.7.19"
        self._late_init_complete = True

    async def fetch_all_data(self: GLinetHub) -> None:
        self._api = AsyncMock()
        await _poll(self, clients)

    monkeypatch.setattr(GLinetHub, "_async_load_router_info", load_router_info)
    monkeypatch.setattr(GLinetHub, "fetch_all_data", fetch_all_data)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    rate = hass.states.get("sensor.phone_download_rate")
    assert rate.state == "2048"
    assert rate.attributes["friendly"] == "2 KB/s"
    assert hass.states.get("sensor.phone_download_rate_2") is None
    assert hass.states.get("sensor.phone_daily_download").state == "0"
    # Never registered before, so named from scratch.
    assert hass.states.get("sensor.laptop_download_rate").state == "10"
    assert hass.states.get("sensor.laptop_daily_download").state == "0"
    # Discovery is off: traffic sensors only, no trackers.
    assert hass.states.async_entity_ids("device_tracker") == []

    # Everything must still be there after a restart.
    before = set(hass.states.async_entity_ids("sensor"))
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert set(hass.states.async_entity_ids("sensor")) == before
    assert hass.states.get("sensor.laptop_download_rate").state == "10"

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
