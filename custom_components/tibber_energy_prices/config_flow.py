import logging
import voluptuous as vol
from aiohttp import ClientError
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .api import get_json, items, ApiError
from .const import DOMAIN, SCOPE

class ConfigFlow(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN):
    DOMAIN = DOMAIN
    VERSION = 1

    @property
    def logger(self):
        return logging.getLogger(__name__)

    @property
    def extra_authorize_data(self):
        return {"scope": SCOPE}

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    async def async_oauth_create_entry(self, data):
        self._oauth_data = data
        try:
            payload = await get_json(async_get_clientsession(self.hass),
                                     data["token"]["access_token"], "/v1/homes")
            self._homes = {str(h.get("id") or h["homeId"]): str(h.get("name") or h.get("id") or h["homeId"])
                           for h in items(payload, "homes")}
        except (ApiError, ClientError, ValueError, KeyError, TimeoutError, TypeError):
            return self.async_abort(reason="cannot_connect")
        if self.source == "reauth":
            home_id = self._get_reauth_entry().data["home_id"]
            if home_id not in self._homes:
                return self.async_abort(reason="wrong_account")
            return await self._finish(home_id)
        if not self._homes:
            return self.async_abort(reason="no_homes")
        if len(self._homes) == 1:
            return await self._finish(next(iter(self._homes)))
        return await self.async_step_home()

    async def async_step_home(self, user_input=None):
        if user_input is not None:
            return await self._finish(user_input["home_id"])
        return self.async_show_form(step_id="home",
            data_schema=vol.Schema({vol.Required("home_id"): vol.In(self._homes)}))

    async def _finish(self, home_id):
        await self.async_set_unique_id(home_id)
        data = {**self._oauth_data, "home_id": home_id}
        if self.source == "reauth":
            self._abort_if_unique_id_mismatch()
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Tibber Energy Prices", data=data)
