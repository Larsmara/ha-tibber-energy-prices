"""Pure price parsing and interval selection."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

INTERVAL = timedelta(minutes=15)
KEYS = ("ordinary", "adjusted", "grid", "effective")

def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Invalid price")
    return result

def parse_item(item):
    start = datetime.fromisoformat(item["time"])
    if start.tzinfo is None:
        raise ValueError("Missing time offset")
    start = start.astimezone(timezone.utc)
    consumption = item["consumption"]
    ordinary = number(consumption["price"])
    adjusted = number(ordinary if consumption.get("subsidizedPrice") is None else consumption["subsidizedPrice"])
    grid = number(0 if consumption.get("thirdPartyPrice") is None else consumption["thirdPartyPrice"])
    return start, dict(zip(KEYS, map(float, (ordinary, adjusted, grid, adjusted + grid))))

def current(rows, now):
    now = now.astimezone(timezone.utc)
    return next((values for start, values in rows.items() if start <= now < start + INTERVAL), None)

def day_prices(rows, day, tz, key):
    return [{"start": start.astimezone(tz).isoformat(), "price": values[key]}
            for start, values in sorted(rows.items()) if start.astimezone(tz).date() == day]
