"""The Car Management integration.

Tracks expiry dates for Romanian vehicle documents (ITP, RCA, rovinieta and
periodic service) and exposes the number of days left as sensors.

There is no I/O of any kind: every value is derived from the config entry,
which is why the integration is declared as ``iot_class: calculated``.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]

type CarManagementConfigEntry = ConfigEntry


async def async_setup_entry(
    hass: HomeAssistant, entry: CarManagementConfigEntry
) -> bool:
    """Set up a vehicle from a config entry."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Re-create the sensors whenever the dates (or the plate) are edited
    # through the Configure button, so the new values take effect at once.
    entry.async_on_unload(entry.add_update_listener(async_update_listener))

    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: CarManagementConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_update_listener(
    hass: HomeAssistant, entry: CarManagementConfigEntry
) -> None:
    """Reload the entry after its options have changed."""
    await hass.config_entries.async_reload(entry.entry_id)
