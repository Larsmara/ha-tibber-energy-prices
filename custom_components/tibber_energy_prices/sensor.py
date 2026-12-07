from datetime import datetime, timedelta
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.core import callback
from .prices import current, day_prices

NAMES = {"ordinary": "Electricity price", "adjusted": "Subsidy-adjusted price",
         "grid": "Variable grid tariff", "effective": "Effective electricity price"}

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(PriceSensor(entry.runtime_data, key) for key in NAMES)

class PriceSensor(CoordinatorEntity, SensorEntity):
    _attr_native_unit_of_measurement = "NOK/kWh"
    _attr_icon = "mdi:cash"
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = NAMES[key]
        self._attr_unique_id = f"{coordinator.home_id}_{key}"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_utc_time_change(
            self.hass, self._tick, minute=[0, 15, 30, 45], second=0))

    @callback
    def _tick(self, now):
        self.async_write_ha_state()

    @property
    def available(self):
        return bool(self.coordinator.data and current(self.coordinator.data, datetime.now(self.coordinator.tz)))

    @property
    def native_value(self):
        row = current(self.coordinator.data or {}, datetime.now(self.coordinator.tz))
        return row[self.key] if row else None

    @property
    def extra_state_attributes(self):
        tz = self.coordinator.tz
        today = datetime.now(tz).date()
        rows = self.coordinator.data or {}
        return {"today": day_prices(rows, today, tz, self.key),
                "tomorrow": day_prices(rows, today + timedelta(days=1), tz, self.key)}
