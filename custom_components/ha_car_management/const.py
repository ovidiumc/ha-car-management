"""Constants for the Car Management integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ha_car_management"

# --- Configuration keys -------------------------------------------------
# Stored on the config entry. The plate lives in `entry.data`, the four
# expiry dates live in `entry.options` so they can be edited from the
# Configure button without recreating the entry.

CONF_PLATE: Final = "numar_masina"
CONF_ITP: Final = "data_itp"
CONF_RCA: Final = "data_rca"
CONF_ROVINIETA: Final = "data_rovinieta"
CONF_SERVICE: Final = "data_service"

#: All document date keys, in the order they are shown in the UI.
DOCUMENT_KEYS: Final[tuple[str, ...]] = (
    CONF_ITP,
    CONF_RCA,
    CONF_ROVINIETA,
    CONF_SERVICE,
)

# --- Date formats -------------------------------------------------------
# Dates are *stored* as ISO (YYYY-MM-DD) because that is what DateSelector
# produces and what sorts correctly. Only the display attribute uses the
# Romanian format.

#: Romanian display format, e.g. 30.11.2026.
DATE_FORMAT_RO: Final = "%d.%m.%Y"

#: Non-ISO formats accepted when parsing, for dates edited by hand or
#: carried over from an older config. ISO is tried first, separately.
ACCEPTED_DATE_FORMATS: Final[tuple[str, ...]] = (
    DATE_FORMAT_RO,
    "%d/%m/%Y",
    "%d-%m-%Y",
)

# --- Sensor attribute names ---------------------------------------------
# Kept in Romanian because they are part of the public entity API: renaming
# them would break any dashboard card, template or automation using them.

ATTR_EXPIRY_DATE: Final = "data_expirare"
ATTR_EXPIRY_DATE_ISO: Final = "data_expirare_iso"
ATTR_PLATE: Final = "numar_masina"
ATTR_DOCUMENT_TYPE: Final = "tip_document"

# --- Config flow error keys ---------------------------------------------

ERROR_INVALID_PLATE: Final = "invalid_plate"
ERROR_ALREADY_CONFIGURED: Final = "already_configured"
