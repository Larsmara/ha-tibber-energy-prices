# Tibber Energy Prices for Home Assistant

Norwegian electricity pricing using the official Tibber Data API, independently of the built-in Tibber integration. Candidate v0.1.0; not yet live-verified.

## Installation

1. Add this repository as a HACS custom repository (Integration), install, and restart HA.
2. Create a confidential OAuth client in the [Tibber Data API portal](https://data-api.tibber.com/). Register the callback https://my.home-assistant.io/redirect/oauth and enable scopes: openid profile email offline_access data-api-user-read data-api-homes-read data-api-prices-read.
3. In HA Settings > Devices & services > Add integration, select Tibber Energy Prices. Enter application credentials in HA only, sign in, and select your home if needed.
4. In Energy settings, edit your existing grid consumption source and select the option to use an entity with the current price. Select Effective electricity price. Do not replace the existing consumption meter.

Four sensors expose current prices in NOK/kWh and today/tomorrow interval attributes. The integration adds the variable grid tariff to the subsidy-adjusted price, falling back to ordinary price where no subsidy applies. Fixed charges are excluded. Existing prices remain usable during temporary API failure until the current interval is missing. This version targets Norwegian accounts and HA's configured local timezone.

## Verification

Run python -m unittest discover -s tests. Live authentication, response envelope, renewal and Energy accounting still require acceptance testing before release.

API: https://data-api.tibber.com/docs/prices/
