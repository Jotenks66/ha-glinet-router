from unittest.mock import MagicMock

from homeassistant.const import EntityCategory

from custom_components.glinet_router.entities.sensor import (
    ClientSensor,
    ClientSensorEntityDescription,
)
from custom_components.glinet_router.entities.sensor_descriptions import (
    CLIENT_BANDWIDTH_SENSORS,
)
from custom_components.glinet_router.models import ClientDeviceInfo


def test_client_ip_sensor() -> None:
    hub = MagicMock()
    hub.router_id = "test_router"
    hub.tracked_devices = {}
    hub.traffic_clients = {}

    device = ClientDeviceInfo("aa:bb:cc:dd:ee:ff", "Test Device")
    device.apply_update({"ip": "192.168.8.10", "online": True})

    description = ClientSensorEntityDescription(
        key="ip_address",
        source_field="ip",
        name="IP address",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.ip_address,
    )

    sensor = ClientSensor(hub, device, description)

    assert sensor.native_value == "192.168.8.10"
    assert sensor.entity_category == EntityCategory.DIAGNOSTIC
    assert sensor.name == "IP address"
    assert sensor.unique_id == "uid/client/aa:bb:cc:dd:ee:ff/ip_address"


def test_client_bandwidth_sensors_are_not_diagnostic() -> None:
    for description in CLIENT_BANDWIDTH_SENSORS:
        assert description.entity_category is None


def test_client_sensor_reads_from_traffic_clients() -> None:
    hub = MagicMock()
    hub.router_id = "test_router"
    hub.tracked_devices = {}

    device = ClientDeviceInfo("aa:bb:cc:dd:ee:ff", "Phone")
    device.apply_update({"online": True, "rx": 12, "tx": 34, "total_rx": 100, "total_tx": 200})
    hub.traffic_clients = {device.mac: device}

    description = ClientSensorEntityDescription(
        key="rx_rate",
        source_field="rx",
        name="Download rate",
        entity_category=None,
        value_fn=lambda d: d.rx_rate,
    )
    sensor = ClientSensor(hub, device, description)

    assert sensor.native_value == 12
    assert sensor.entity_category is None
    assert sensor.extra_state_attributes == {"friendly": "12 B/s"}


def test_client_daily_sensors_are_registered() -> None:
    keys = {description.key for description in CLIENT_BANDWIDTH_SENSORS}
    assert {"daily_rx", "daily_tx"} <= keys
