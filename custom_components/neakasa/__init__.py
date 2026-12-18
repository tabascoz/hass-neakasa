"""Neakasa integration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from homeassistant.const import (
    CONF_PASSWORD,
    CONF_USERNAME,
    Platform,
)
from homeassistant.core import callback
from homeassistant.helpers.device_registry import (
    async_entries_for_config_entry,
)
from homeassistant.helpers.device_registry import (
    async_get as get_device_registry,
)

from .api_manager import clear_shared_api
from .config_flow import NeakasaConfigFlow
from .const import _LOGGER, DOMAIN, OPTION_KEYS
from .coordinator import NeakasaCoordinator
from .data import NeakasaConfigEntry, NeakasaData
from .log_redact import device_label, entry_label

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceEntry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.TEXT,
    Platform.VACUUM,
]


def _current_identifiers(
    config_entry: ConfigEntry, coordinator: NeakasaCoordinator
) -> set[tuple[str, str]]:
    """
    Return the device identifiers this entry describes now.

    The account device is named by the config entry, not by the credentials,
    so reconfiguring the entry to another Neakasa account describes the same
    device. The machines are named by their iotId, which the account sharing
    keeps the same, so their entities and ids survive a reconfiguration.
    """
    identifiers = {(DOMAIN, f"account:{config_entry.entry_id}")}
    identifiers |= {(DOMAIN, iot_id) for iot_id in coordinator.data}
    return identifiers


def _device_log_label(device: DeviceEntry) -> str:
    """Return the word this device keeps in the journal, one per thing."""
    ours = {value for kind, value in device.identifiers if kind == DOMAIN}
    machines = sorted(v for v in ours if not v.startswith("account:"))
    if machines:
        return device_label(machines[0])
    return device.name or entry_label(device.id)


@callback
def _prune_devices_this_entry_no_longer_describes(
    hass: HomeAssistant, config_entry: ConfigEntry, coordinator: NeakasaCoordinator
) -> None:
    """
    Forget the devices this entry created and no longer describes.

    Home Assistant keeps devices in the registry once they exist. When the
    entry is set up again with other credentials, the account device from
    before would otherwise stay, shown with an entity that can only be
    unavailable; a device taken off the account would stay too. Only
    devices belonging to this entry are considered.

    The enumeration has to be the one keyed by the config entry: `async_get_devices`
    with no filters walks only the identifier and connection indexes
    (`helpers/device_registry.py:1176 get_entries`), so it returned nothing
    and nothing was ever forgotten - the unit carried two account devices from
    earlier credentials for the whole of 2026-10-26. `async_entries_for_config_entry`
    walks the index that is always present.
    """
    current = _current_identifiers(config_entry, coordinator)
    registry = get_device_registry(hass)
    for device in async_entries_for_config_entry(registry, config_entry.entry_id):
        if device.identifiers & current:
            continue
        _LOGGER.info(
            "Forgetting device %s: this entry no longer describes it",
            _device_log_label(device),
        )
        registry.async_remove_device(device.id)


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001 - required by Home Assistant's hook
    config_entry: ConfigEntry,
    device_entry: DeviceEntry,
) -> bool:
    """Allow HA to drop a device this entry no longer describes."""
    entry = cast("NeakasaConfigEntry", config_entry)
    if entry.runtime_data is None:
        return True
    return not bool(
        device_entry.identifiers
        & _current_identifiers(config_entry, entry.runtime_data.coordinator)
    )


def _current_options(config_entry: ConfigEntry) -> dict[str, Any]:
    """
    Return *config_entry*'s options keeping only the keys this integration offers.

    The keys are the ones ``OPTION_KEYS`` names, which is also the set the options
    form shows, so an entry cannot carry a setting no step reads.
    """
    return {
        key: value for key, value in config_entry.options.items() if key in OPTION_KEYS
    }


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """
    Bring a config entry up to the current version.

    V1 entries stored ``device_id``, ``friendly_name``, ``username``, ``password``
    in data and used the device IOT ID as the unique_id.  V2 keeps only
    ``username`` + ``password`` and uses ``account:{username}`` as the unique_id.
    V3 drops options no settings step offers any more. A temporary write harness
    saved ``debug_probe`` and its two companions on entries that were already
    installed when it was removed, and an options save only rewrites the keys the
    form shows, so those keys stayed: nothing reads them, but they are copied
    verbatim into the diagnostics file a user shares to ask what is wrong.
    V4 prunes ``stats_lookback_days`` for the same reason. The form offered it as
    a window over the cloud's history, but no code ever read it - the record
    request has always asked for the seven days ``api.py`` computes itself - so
    the setting promised a thing nothing did. Entries installed before it was
    dropped still carry it until this version moves them to the keys the form
    actually shows.
    """
    if config_entry.version == 1:
        _LOGGER.debug(
            "Migrating config entry %s from V1",
            entry_label(config_entry.entry_id),
        )

        username = config_entry.data[CONF_USERNAME]
        password = config_entry.data[CONF_PASSWORD]

        new_data = {
            CONF_USERNAME: username,
            CONF_PASSWORD: password,
        }
        new_unique_id = f"account:{username.lower()}"

        hass.config_entries.async_update_entry(
            config_entry,
            data=new_data,
            unique_id=new_unique_id,
            options=_current_options(config_entry),
            version=NeakasaConfigFlow.VERSION,
        )
    elif config_entry.version < NeakasaConfigFlow.VERSION:
        _LOGGER.debug(
            "Pruning options no settings step offers on config entry %s",
            entry_label(config_entry.entry_id),
        )
        hass.config_entries.async_update_entry(
            config_entry,
            options=_current_options(config_entry),
            version=NeakasaConfigFlow.VERSION,
        )
    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up Neakasa Integration from a config entry."""
    entry = cast("NeakasaConfigEntry", config_entry)

    coordinator = NeakasaCoordinator(hass, config_entry)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = NeakasaData(coordinator=coordinator)
    _prune_devices_this_entry_no_longer_describes(hass, config_entry, coordinator)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def _async_update_listener(
    hass: HomeAssistant, config_entry: ConfigEntry
) -> None:
    """Handle config options update."""
    await hass.config_entries.async_reload(config_entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    entry = cast("NeakasaConfigEntry", config_entry)

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator = entry.runtime_data.coordinator
        clear_shared_api(coordinator.username, coordinator.password)

    return unload_ok
