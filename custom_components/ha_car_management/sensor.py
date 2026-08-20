"""Sensor platform for the Car Management integration.

Each vehicle gets one sensor per document. The state is the number of whole
days left until the document expires, so it goes negative once expired --
which is what makes `< 0` a usable "already expired" test in automations.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from . import CarManagementConfigEntry
from .const import (
    ACCEPTED_DATE_FORMATS,
    ATTR_DOCUMENT_TYPE,
    ATTR_EXPIRY_DATE,
    ATTR_EXPIRY_DATE_ISO,
    ATTR_PLATE,
    CONF_ITP,
    CONF_PLATE,
    CONF_RCA,
    CONF_ROVINIETA,
    CONF_SERVICE,
    DATE_FORMAT_RO,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

# Nothing is polled or fetched, so unlimited parallel updates are fine.
PARALLEL_UPDATES = 0


def parse_expiry_date(raw: str) -> date | None:
    """Parse a stored expiry date, or return None if it is unusable.

    ISO (``YYYY-MM-DD``) is what the date picker writes and is tried first.
    The Romanian formats are accepted as a fallback so a date typed or
    restored by hand still works instead of silently breaking the sensor.
    """
    if (parsed := dt_util.parse_date(raw)) is not None:
        return parsed

    for date_format in ACCEPTED_DATE_FORMATS:
        try:
            return datetime.strptime(raw, date_format).date()
        except ValueError:
            continue

    return None


@dataclass(frozen=True, kw_only=True)
class CarDocumentSensorEntityDescription(SensorEntityDescription):
    """Describes one tracked vehicle document."""

    #: Config entry option holding the expiry date for this document.
    option_key: str
    #: Human-readable document name, exposed as the `tip_document` attribute.
    document_label: str


SENSOR_DESCRIPTIONS: tuple[CarDocumentSensorEntityDescription, ...] = (
    CarDocumentSensorEntityDescription(
        key="itp",
        translation_key="itp",
        option_key=CONF_ITP,
        document_label="ITP",
        icon="mdi:car-key",
    ),
    CarDocumentSensorEntityDescription(
        key="rca",
        translation_key="rca",
        option_key=CONF_RCA,
        document_label="RCA",
        icon="mdi:shield-check",
    ),
    CarDocumentSensorEntityDescription(
        key="rovinieta",
        translation_key="rovinieta",
        option_key=CONF_ROVINIETA,
        document_label="Rovinietă",
        icon="mdi:cash-check",
    ),
    CarDocumentSensorEntityDescription(
        key="service",
        translation_key="service",
        option_key=CONF_SERVICE,
        document_label="Service",
        icon="mdi:wrench",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CarManagementConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the document sensors for one vehicle."""
    async_add_entities(
        CarDocumentSensor(entry, description) for description in SENSOR_DESCRIPTIONS
    )


class CarDocumentSensor(SensorEntity):
    """Days remaining until one vehicle document expires."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_state_class = SensorStateClass.MEASUREMENT

    entity_description: CarDocumentSensorEntityDescription

    def __init__(
        self,
        entry: CarManagementConfigEntry,
        description: CarDocumentSensorEntityDescription,
    ) -> None:
        """Initialise the sensor."""
        self.entity_description = description
        self._entry = entry

        # Keyed on entry_id rather than on the plate, so that renaming the
        # plate in the options flow does not orphan the entity and its history.
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=self._plate,
            manufacturer="Car Management",
            model="Vehicul",
            serial_number=self._plate,
        )

    @property
    def _plate(self) -> str:
        """Return the licence plate of this vehicle."""
        return self._entry.data.get(CONF_PLATE) or self._entry.unique_id or "?"

    def _expiry_date(self) -> date | None:
        """Return the configured expiry date, or None if unset/unparseable."""
        raw = self._entry.options.get(self.entity_description.option_key)
        if not raw:
            return None

        parsed = parse_expiry_date(raw)
        if parsed is None:
            _LOGGER.warning(
                "Data de expirare invalida pentru %s (%s): %r - se asteapta "
                "ZZ.LL.AAAA sau AAAA-LL-ZZ",
                self._plate,
                self.entity_description.document_label,
                raw,
            )
        return parsed

    @property
    def native_value(self) -> int | None:
        """Return whole days left; negative once the document has expired."""
        expiry = self._expiry_date()
        if expiry is None:
            return None
        return (expiry - dt_util.now().date()).days

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the document metadata.

        `data_expirare` is the Romanian display format, meant to be dropped
        straight into a card or a notification. `data_expirare_iso` keeps the
        machine-readable form for templates that need to do date maths.
        """
        expiry = self._expiry_date()
        return {
            ATTR_EXPIRY_DATE: (
                expiry.strftime(DATE_FORMAT_RO) if expiry is not None else None
            ),
            ATTR_EXPIRY_DATE_ISO: expiry.isoformat() if expiry is not None else None,
            ATTR_PLATE: self._plate,
            ATTR_DOCUMENT_TYPE: self.entity_description.document_label,
        }

    async def async_added_to_hass(self) -> None:
        """Recalculate the countdown when the local date rolls over."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_change(
                self.hass, self._handle_date_change, hour=0, minute=0, second=0
            )
        )

    @callback
    def _handle_date_change(self, now: datetime) -> None:
        """Write a fresh state at local midnight."""
        self.async_write_ha_state()
