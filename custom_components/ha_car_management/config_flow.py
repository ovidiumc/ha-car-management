"""Config and options flow for the Car Management integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_PLATE,
    DOCUMENT_KEYS,
    DOMAIN,
    ERROR_ALREADY_CONFIGURED,
    ERROR_INVALID_PLATE,
)


def normalise_plate(raw: str) -> str:
    """Normalise a licence plate so it can be used as a stable unique id.

    Collapses runs of whitespace and uppercases, so that "b 123 abc",
    "B  123  ABC" and "B 123 ABC" all resolve to the same vehicle.
    """
    return " ".join(raw.split()).upper()


def _document_schema(defaults: Mapping[str, Any]) -> dict[Any, Any]:
    """Build the four date fields, pre-filled with the current values.

    The dates are optional: a car without a rovinieta still gets the sensor,
    it simply reports ``unknown`` until a date is entered.
    """
    return {
        vol.Optional(
            key, description={"suggested_value": defaults.get(key)}
        ): selector.DateSelector()
        for key in DOCUMENT_KEYS
    }


def _selected_dates(user_input: Mapping[str, Any]) -> dict[str, str]:
    """Keep only the date fields the user actually filled in."""
    return {key: user_input[key] for key in DOCUMENT_KEYS if user_input.get(key)}


class CarManagementConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding a vehicle."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a vehicle, keyed by its licence plate."""
        errors: dict[str, str] = {}

        if user_input is not None:
            plate = normalise_plate(user_input[CONF_PLATE])

            if not plate:
                errors[CONF_PLATE] = ERROR_INVALID_PLATE
            else:
                # The plate is the unique id, so the same car cannot be
                # added twice even if typed with different spacing/casing.
                await self.async_set_unique_id(plate)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=plate,
                    data={CONF_PLATE: plate},
                    options=_selected_dates(user_input),
                )

        suggested: dict[str, Any] = dict(user_input or {})

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_PLATE,
                        description={"suggested_value": suggested.get(CONF_PLATE)},
                    ): selector.TextSelector(),
                    **_document_schema(suggested),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CarManagementOptionsFlow:
        """Return the options flow handler."""
        return CarManagementOptionsFlow()


class CarManagementOptionsFlow(OptionsFlow):
    """Edit the plate and the expiry dates of an existing vehicle.

    ``self.config_entry`` is provided by Home Assistant; assigning it here
    has been deprecated since 2024.11 and removed in 2025.12.
    """

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the vehicle options."""
        entry = self.config_entry
        errors: dict[str, str] = {}

        if user_input is not None:
            plate = normalise_plate(user_input[CONF_PLATE])

            if not plate:
                errors[CONF_PLATE] = ERROR_INVALID_PLATE
            elif self._plate_taken(plate):
                errors[CONF_PLATE] = ERROR_ALREADY_CONFIGURED
            else:
                if plate != entry.unique_id:
                    # Renaming is safe: entity unique ids are derived from
                    # the entry_id, not from the plate, so history and any
                    # dashboard references survive the change.
                    self.hass.config_entries.async_update_entry(
                        entry,
                        title=plate,
                        unique_id=plate,
                        data={**entry.data, CONF_PLATE: plate},
                    )

                return self.async_create_entry(data=_selected_dates(user_input))

        current: dict[str, Any] = {
            CONF_PLATE: entry.data.get(CONF_PLATE, entry.unique_id),
            **entry.options,
        }
        if user_input is not None:
            current.update(user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_PLATE,
                        description={"suggested_value": current.get(CONF_PLATE)},
                    ): selector.TextSelector(),
                    **_document_schema(current),
                }
            ),
            errors=errors,
        )

    def _plate_taken(self, plate: str) -> bool:
        """Return True if another configured vehicle already uses this plate."""
        return any(
            other.entry_id != self.config_entry.entry_id and other.unique_id == plate
            for other in self.hass.config_entries.async_entries(DOMAIN)
        )
