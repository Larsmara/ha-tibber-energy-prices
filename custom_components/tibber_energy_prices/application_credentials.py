from homeassistant.components.application_credentials import AuthorizationServer

async def async_get_authorization_server(hass):
    return AuthorizationServer(
        authorize_url="https://thewall.tibber.com/connect/authorize",
        token_url="https://thewall.tibber.com/connect/token",
    )
