"""Read-only official Tibber Data API client."""
from aiohttp import ClientTimeout
from urllib.parse import quote, urljoin, urlsplit
from .const import BASE_URL

class ApiError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"Tibber API HTTP {status}")

async def get_json(http, token, path, params=None):
    url = urljoin(BASE_URL, path)
    target = urlsplit(url)
    if target.scheme != "https" or target.netloc != "data-api.tibber.com":
        raise ValueError("Unexpected Tibber API URL")
    async with http.get(url, params=params, headers={"Authorization": f"Bearer {token}"},
                        timeout=ClientTimeout(total=20), allow_redirects=False) as response:
        if response.status != 200:
            raise ApiError(response.status)
        return await response.json()

def items(payload, key):
    if isinstance(payload, list):
        return payload
    for name in (key, "items"):
        if isinstance(payload.get(name), list):
            return payload[name]
    raise ValueError("Unexpected Tibber response")

async def fetch_prices(http, token, home_id, since, end):
    from .prices import parse_item, INTERVAL
    path = f"/v1/homes/{quote(home_id, safe='')}/prices"
    params = {"since": since.isoformat()}
    rows = {}
    for _ in range(4):
        page = await get_json(http, token, path, params)
        batch = items(page, "prices")
        for item in batch:
            start, values = parse_item(item)
            if since <= start < end:
                rows[start] = values
        if not batch or (rows and max(rows) + INTERVAL >= end):
            break
        path = page.get("next") if isinstance(page, dict) else None
        if not path:
            break
        params = None
    return rows
