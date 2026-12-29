"""Config flow for Lynk & Co integration."""

import logging
import re

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.selector import (
    FileSelector,
    FileSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .car_image import ACCEPT, InvalidImage, async_remove_image, async_store_image
from .const import (
    CONFIG_CAR_IMAGE,
    CONFIG_CAR_NAME_KEY,
    CONFIG_REMOVE_CAR_IMAGE,
    CONFIG_CHARGE_BELOW_PERCENT,
    CONFIG_SERVICE_DUE_DAYS,
    CONFIG_SERVICE_DUE_KM,
    CONFIG_STALE_HOURS,
    DEFAULT_CHARGE_BELOW_PERCENT,
    DEFAULT_SERVICE_DUE_DAYS,
    DEFAULT_SERVICE_DUE_KM,
    DEFAULT_STALE_HOURS,
    CONFIG_2FA_KEY,
    CONFIG_DARK_HOURS_END,
    CONFIG_DARK_HOURS_START,
    CONFIG_EMAIL_KEY,
    CONFIG_LOGIN_METHOD_DIRECT,
    CONFIG_LOGIN_METHOD_REDIRECT,
    CONFIG_PASSWORD_KEY,
    CONFIG_REDIRECT_URI_KEY,
    CONFIG_SCAN_INTERVAL_KEY,
    CONFIG_VERIFY_CERTIFICATE,
    CONFIG_VIN_KEY,
    DOMAIN,
    STORAGE_REFRESH_TOKEN_KEY,
)
from .login_flow import (
    extract_auth_code,
    get_auth_uri,
    get_tokens_from_redirect_uri,
    get_user_vins,
    login,
    two_factor_authentication,
)
from .migration import (
    CONF_MIGRATE_FROM,
    LEGACY_DOMAIN,
    async_copy_legacy_tokens,
    legacy_entries,
)
from .token_manager import (
    STORAGE_CCC_TOKEN_KEY,
    decode_jwt_token,
    get_token_storage,
    send_device_login,
)

_LOGGER = logging.getLogger(__name__)

STEP_DIRECT_LOGIN_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONFIG_EMAIL_KEY): str,
        vol.Required(CONFIG_PASSWORD_KEY): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD, autocomplete="current-password"
            )
        ),
        vol.Optional(CONFIG_VERIFY_CERTIFICATE, default=True): bool,
    }
)

STEP_DIRECT_LOGIN_2FA_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONFIG_2FA_KEY): str,
    }
)

STEP_REDIRECT_LOGIN_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONFIG_REDIRECT_URI_KEY): str,
        vol.Optional(CONFIG_VERIFY_CERTIFICATE, default=True): bool,
    }
)


def is_valid_email(email: str) -> bool:
    """Validate the email format using a regex pattern."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Lynk & Co."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow state."""
        self._reauth_entry: config_entries.ConfigEntry | None = None
        self._login_code_verifier: str | None = None
        self._session: aiohttp.ClientSession | None = None
        self._verify_certificate = True
        self._login_details: dict[str, str | None] = {}

    @staticmethod
    def async_get_options_flow(config_entry):
        """Return the options flow handler."""
        return OptionsFlowHandler()

    def _login_schema(self, schema: vol.Schema) -> vol.Schema:
        """Show the certificate choice as it is now (a re-login keeps the car's)."""
        return self.add_suggested_values_to_schema(
            schema, {CONFIG_VERIFY_CERTIFICATE: self._verify_certificate}
        )

    def _use_entry(self, entry: config_entries.ConfigEntry) -> None:
        """Log in again for a car that is already set up."""
        self._reauth_entry = entry
        self._verify_certificate = entry.options.get(CONFIG_VERIFY_CERTIFICATE, True)

    async def _finalize_with_tokens(
        self, access_token: str, refresh_token: str, id_token: str
    ) -> config_entries.ConfigFlowResult:
        token_storage = get_token_storage(self.hass)
        tokens = await token_storage.async_load() or {}
        tokens[STORAGE_REFRESH_TOKEN_KEY] = refresh_token
        ccc_token = await send_device_login(self.hass, access_token)
        if ccc_token:
            tokens[STORAGE_CCC_TOKEN_KEY] = ccc_token
        else:
            _LOGGER.error("New ccc token is none")
        await token_storage.async_save(tokens)

        # Decode User ID from ID Token (the JWT payload)
        claims = decode_jwt_token(id_token)
        user_id = claims.get("snowflakeId")

        # Retrieve VINs by querying the API
        vins = (
            await get_user_vins(
                self.hass, ccc_token, user_id, self._verify_certificate
            )
            if ccc_token and user_id
            else []
        )
        vin = vins[0] if vins else None
        if not vin:
            _LOGGER.error("No VINs found for the user")
            return self.async_abort(reason="no_vins_found")

        if self._reauth_entry is not None:
            # Re-login of an existing entry: keep the entry, its options and
            # all entities; only the stored tokens (and VIN) change.
            old_vin = self._reauth_entry.data.get(CONFIG_VIN_KEY)
            if old_vin and vin != old_vin and old_vin in vins:
                vin = old_vin
            reason = (
                "reconfigure_successful"
                if self.source == config_entries.SOURCE_RECONFIGURE
                else "reauth_successful"
            )
            return self.async_update_reload_and_abort(
                self._reauth_entry,
                data={**self._reauth_entry.data, CONFIG_VIN_KEY: vin},
                options={
                    **self._reauth_entry.options,
                    CONFIG_VERIFY_CERTIFICATE: self._verify_certificate,
                },
                reason=reason,
            )

        # New entry: take the first car on the account that is not added yet.
        added = {
            entry.data.get(CONFIG_VIN_KEY) for entry in self._async_current_entries()
        }
        vin = next((v for v in vins if v not in added), None)
        if vin is None:
            return self.async_abort(reason="already_configured")

        # Ask for the car's name first (the car does not send it).
        self._new_vin = vin
        return await self.async_step_car_name()

    async def async_step_car_name(self, user_input=None):
        """Ask what the car is called; shown in HA and on the dashboard card."""
        if user_input is not None:
            name = (user_input.get(CONFIG_CAR_NAME_KEY) or "").strip() or "Lynk & Co"
            return self.async_create_entry(
                title=name,
                data={CONFIG_VIN_KEY: self._new_vin},
                options={CONFIG_VERIFY_CERTIFICATE: self._verify_certificate},
            )
        return self.async_show_form(
            step_id="car_name",
            data_schema=vol.Schema(
                {vol.Required(CONFIG_CAR_NAME_KEY, default="Lynk & Co 01"): str}
            ),
        )

    async def async_step_user(self, user_input=None):
        """Handle a flow initialized by the user."""

        options = [CONFIG_LOGIN_METHOD_REDIRECT, CONFIG_LOGIN_METHOD_DIRECT]
        if self._reauth_entry is None and legacy_entries(self.hass):
            # A car set up under the old `lynkco` domain: offer to bring it over.
            options.insert(0, "import_legacy")
        return self.async_show_menu(step_id="user", menu_options=options)

    async def async_step_import_legacy(self, user_input=None):
        """Bring over a car from the old `lynkco` domain (settings, login, entities)."""
        entries = legacy_entries(self.hass)
        if not entries:
            return self.async_abort(reason="no_legacy_entry")
        old = entries[0]
        if user_input is None:
            return self.async_show_form(
                step_id="import_legacy",
                description_placeholders={"name": old.title, "domain": LEGACY_DOMAIN},
            )
        if not await async_copy_legacy_tokens(self.hass):
            _LOGGER.warning("No saved login found under '%s'; a new login will be asked", LEGACY_DOMAIN)
        return self.async_create_entry(
            title=old.title,
            data={**old.data, CONF_MIGRATE_FROM: old.entry_id},
            options=dict(old.options),
        )

    async def async_step_redirect_login(self, user_input=None):
        """Handle the redirect login flow."""
        errors = {}

        if user_input:
            self._verify_certificate = user_input.get(CONFIG_VERIFY_CERTIFICATE, True)
            redirect_uri = user_input.get(CONFIG_REDIRECT_URI_KEY)
            login_code_verifier = self._login_code_verifier

            if redirect_uri and login_code_verifier:
                if extract_auth_code(redirect_uri) is None:
                    errors["redirect_uri"] = "invalid_redirect_uri"
                else:
                    async with aiohttp.ClientSession() as session:
                        (
                            access_token,
                            refresh_token,
                            id_token,
                        ) = await get_tokens_from_redirect_uri(
                            redirect_uri, login_code_verifier, session
                        )

                    if access_token and refresh_token and id_token:
                        return await self._finalize_with_tokens(
                            access_token, refresh_token, id_token
                        )
                    errors["missing_details"] = "missing_details"
            else:
                errors["missing_details"] = "missing_details"

        auth_url, code_verifier, _ = get_auth_uri()
        self._login_code_verifier = code_verifier

        return self.async_show_form(
            step_id="redirect_login",
            data_schema=self._login_schema(STEP_REDIRECT_LOGIN_DATA_SCHEMA),
            description_placeholders={"auth_url": auth_url},
            errors=errors,
        )

    async def async_step_direct_login(self, user_input=None):
        """Handle a flow initialized by the user."""
        errors = {}

        if self._session is None or self._session.closed:
            jar = aiohttp.CookieJar(quote_cookie=False)
            self._session = aiohttp.ClientSession(cookie_jar=jar)
        session = self._session

        if user_input:
            self._verify_certificate = user_input.get(CONFIG_VERIFY_CERTIFICATE, True)
            email = user_input.get("email")
            password = user_input.get("password")

            if not email or not password:
                errors["missing_details"] = "missing_details"
            elif not is_valid_email(email):
                errors["email"] = "invalid_email"

            if not errors:
                (
                    x_ms_cpim_trans_value,
                    x_ms_cpim_csrf_token,
                    page_view_id,
                    referer_url,
                    code_verifier,
                ) = await login(email, password, session)

                if None not in (x_ms_cpim_trans_value, x_ms_cpim_csrf_token):
                    self._login_details = {
                        "x_ms_cpim_trans_value": x_ms_cpim_trans_value,
                        "x_ms_cpim_csrf_token": x_ms_cpim_csrf_token,
                        "page_view_id": page_view_id,
                        "referer_url": referer_url,
                        "code_verifier": code_verifier,
                    }
                    return await self.async_step_direct_login_2fa()
                # Handle the case where any of the required items are None
                errors["base"] = "login_failed"
            else:
                # Re-show the form with errors if validation fails
                return self.async_show_form(
                    step_id="direct_login",
                    data_schema=self._login_schema(STEP_DIRECT_LOGIN_DATA_SCHEMA),
                    errors=errors,
                )
        return self.async_show_form(
            step_id="direct_login",
            data_schema=self._login_schema(STEP_DIRECT_LOGIN_DATA_SCHEMA),
            errors=errors,
        )

    async def async_step_direct_login_2fa(self, user_input=None):
        """Handle the second step for inputting the 2FA code."""
        errors = {}
        session = self._session

        if user_input is not None and session is not None:
            two_fa_code = user_input.get("2fa")
            login_details = self._login_details

            try:
                access_token, refresh_token, id_token = await two_factor_authentication(
                    two_fa_code,
                    login_details.get("x_ms_cpim_trans_value"),
                    login_details.get("x_ms_cpim_csrf_token"),
                    login_details.get("page_view_id"),
                    login_details.get("referer_url"),
                    login_details.get("code_verifier"),
                    session,
                )

                if access_token and refresh_token and id_token:
                    # Close the session, the login is complete
                    await session.close()
                    self._session = None
                    return await self._finalize_with_tokens(
                        access_token, refresh_token, id_token
                    )
                errors["base"] = "invalid_2fa_code"
            except Exception as e:
                _LOGGER.error(
                    "Error during two-factor authentication: %s", e, exc_info=True
                )
                errors["base"] = "two_factor_auth_failed"

        # Show the form again with any errors
        return self.async_show_form(
            step_id="direct_login_2fa",
            data_schema=STEP_DIRECT_LOGIN_2FA_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data=None):
        """Started by Home Assistant when the stored login stops working."""
        self._use_entry(self._get_reauth_entry())
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        """Explain why a new login is needed, then pick a login method."""
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    async def async_step_reconfigure(self, user_input=None):
        """Let the user log in again at any time from the integration page."""
        self._use_entry(self._get_reconfigure_entry())
        return await self.async_step_user()


class OptionsFlowHandler(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None) -> config_entries.ConfigFlowResult:
        errors = {}
        if user_input is not None:
            user_input = dict(user_input)
            file_id = user_input.pop(CONFIG_CAR_IMAGE, None)
            remove = user_input.pop(CONFIG_REMOVE_CAR_IMAGE, False)
            try:
                if file_id:
                    await async_store_image(self.hass, self.config_entry.entry_id, file_id)
                elif remove:
                    await async_remove_image(self.hass, self.config_entry.entry_id)
            except InvalidImage as err:
                _LOGGER.warning("Car photo not accepted: %s", err)
                errors[CONFIG_CAR_IMAGE] = "invalid_image"
            if not errors:
                name = (user_input.pop(CONFIG_CAR_NAME_KEY, "") or "").strip()
                if name and name != self.config_entry.title:
                    self.hass.config_entries.async_update_entry(self.config_entry, title=name)
                # Save the options and conclude the options flow
                return self.async_create_entry(title="", data=user_input)

        data_schema = vol.Schema(
            {
                vol.Required(CONFIG_CAR_NAME_KEY, default=self.config_entry.title): str,
                vol.Required(
                    CONFIG_SCAN_INTERVAL_KEY,
                    default=self.config_entry.options.get(
                        CONFIG_SCAN_INTERVAL_KEY, 120
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=60, max=1440)),
                vol.Required(
                    CONFIG_DARK_HOURS_START,
                    default=self.config_entry.options.get(CONFIG_DARK_HOURS_START, 1),
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
                vol.Required(
                    CONFIG_DARK_HOURS_END,
                    default=self.config_entry.options.get(CONFIG_DARK_HOURS_END, 5),
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
                vol.Required(
                    CONFIG_STALE_HOURS,
                    default=self.config_entry.options.get(CONFIG_STALE_HOURS, DEFAULT_STALE_HOURS),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=168)),
                vol.Required(
                    CONFIG_SERVICE_DUE_KM,
                    default=self.config_entry.options.get(CONFIG_SERVICE_DUE_KM, DEFAULT_SERVICE_DUE_KM),
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=50000)),
                vol.Required(
                    CONFIG_SERVICE_DUE_DAYS,
                    default=self.config_entry.options.get(CONFIG_SERVICE_DUE_DAYS, DEFAULT_SERVICE_DUE_DAYS),
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=365)),
                vol.Required(
                    CONFIG_CHARGE_BELOW_PERCENT,
                    default=self.config_entry.options.get(CONFIG_CHARGE_BELOW_PERCENT, DEFAULT_CHARGE_BELOW_PERCENT),
                ): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
                vol.Optional(
                    CONFIG_VERIFY_CERTIFICATE,
                    default=self.config_entry.options.get(CONFIG_VERIFY_CERTIFICATE, True),
                ): bool,
                vol.Optional(CONFIG_CAR_IMAGE): FileSelector(FileSelectorConfig(accept=ACCEPT)),
                vol.Optional(CONFIG_REMOVE_CAR_IMAGE, default=False): bool,
            }
        )

        # Display or re-display the form with the current options as defaults
        return self.async_show_form(
            step_id="init",
            data_schema=data_schema,
            errors=errors,
        )
