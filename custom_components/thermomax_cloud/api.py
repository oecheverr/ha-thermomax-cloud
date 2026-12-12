"""Minimal client for the Thermomax cloud (the one used by the Thermomax app).

This API is not documented or supported by the manufacturer. It was worked out
from the behaviour of the Android app and may change at any time.

- login:   POST {API}/login?appId=1100
           {"account": ..., "password": base64(RSA_PKCS1(account + "##" + password))}
- auth:    header "tecovie-auth: <tokenType> <accessToken>"
- control: POST {API}/device/ctrl {"deviceId": ..., "models": [{"code": "onoff1", "value": "1"}]}
"""

from __future__ import annotations

import base64
import json
import logging
from typing import Any

import aiohttp
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding

from .const import API, APP_ID, BASE_URL, PUB_KEY

_LOGGER = logging.getLogger(__name__)


class ThermomaxError(Exception):
    """Generic error returned by the cloud."""


class ThermomaxAuthError(ThermomaxError):
    """Wrong credentials or expired session."""


def encrypt_password(account: str, password: str) -> str:
    """Encrypt the password the same way the app does (so it is never stored in clear)."""
    key = serialization.load_der_public_key(base64.b64decode(PUB_KEY))
    data = f"{account}##{password}".encode()
    return base64.b64encode(key.encrypt(data, padding.PKCS1v15())).decode()


class ThermomaxApi:
    """Thermomax cloud client."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        account: str,
        enc_password: str,
        language: str = "en",
        time_zone: str = "Europe/Madrid",
    ) -> None:
        self._session = session
        self._account = account
        self._enc_password = enc_password
        self._language = language
        self._time_zone = time_zone
        self._auth: str | None = None

    async def _post(self, path: str, body: dict[str, Any], auth: bool = True) -> Any:
        headers = {
            "Content-Type": "application/json",
            "lang": self._language,
            "timezone": self._time_zone,
            "app-agent": json.dumps(
                {"clientType": "android", "model": "HomeAssistant", "brand": "HA", "osVersion": "14"}
            ),
        }
        if auth and self._auth:
            headers["tecovie-auth"] = self._auth
        try:
            async with self._session.post(
                f"{BASE_URL}{path}",
                params={"appId": APP_ID},
                json=body,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                status = resp.status
                text = await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise ThermomaxError(f"connection error: {err}") from err
        try:
            data = json.loads(text)
        except ValueError as err:
            raise ThermomaxError(f"non-JSON answer ({status}): {text[:200]}") from err
        code = data.get("code", 200)
        if code in (401, 402):
            raise ThermomaxAuthError(data.get("msg") or str(code))
        if code != 200:
            raise ThermomaxError(f"{path}: code {code}: {data.get('msg')}")
        return data.get("data")

    async def login(self) -> None:
        """Log in and keep the access token."""
        body = {
            "account": self._account,
            "password": self._enc_password,
            "pushData": {"appDeviceId": "", "appDeviceOs": "Android"},
        }
        try:
            data = await self._post(f"{API}/login", body, auth=False)
        except ThermomaxAuthError:
            raise
        except ThermomaxError as err:
            raise ThermomaxAuthError(str(err)) from err
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                data = None
        if not isinstance(data, dict) or "accessToken" not in data:
            raise ThermomaxAuthError("login answer without token")
        self._auth = f"{data.get('tokenType', 'Bearer')} {data['accessToken']}"
        _LOGGER.debug("Thermomax: logged in")

    async def call(self, path: str, body: dict[str, Any]) -> Any:
        """Call the API; if the session has expired, log in again once."""
        if not self._auth:
            await self.login()
        try:
            return await self._post(path, body)
        except ThermomaxAuthError:
            await self.login()
            return await self._post(path, body)

    async def houses(self) -> list[dict[str, Any]]:
        """All homes of the account, including homes shared with it ("Joined")."""
        return _as_list(await self.call(f"{API}/house/list/all", {}))

    async def device_list(self, house_id: Any, services: list[str]) -> list[dict[str, Any]]:
        """Devices of one home."""
        data = await self.call(f"{API}/device/list", {"houseId": house_id, "services": services})
        return _as_list(data)

    async def all_devices(self, services: list[str]) -> list[dict[str, Any]]:
        """Devices of every home, each one tagged with its home name."""
        result: list[dict[str, Any]] = []
        for house in await self.houses():
            hid = house.get("id") or house.get("houseId")
            if hid is None:
                continue
            for dev in await self.device_list(hid, services):
                dev.setdefault("houseId", hid)
                dev["_houseName"] = house.get("houseName") or str(hid)
                result.append(dev)
        return result

    async def find_by_key(self, device_key: str) -> tuple[str, Any] | None:
        """Find a device by its key (the 12-character code of the WiFi module).

        Needed for some shared homes, whose device list comes back empty.
        Returns (deviceId, houseId) or None.
        """
        for path, body in (
            (f"{API}/device/find/by/product/key", {"deviceKey": device_key}),
            (f"{API}/device/getDetailByMac", {"code": device_key}),
        ):
            try:
                raw = await self.call(path, body)
            except ThermomaxAuthError:
                raise
            except ThermomaxError as err:
                _LOGGER.debug("Thermomax: %s failed: %s", path, err)
                continue
            if isinstance(raw, str):
                try:
                    raw = json.loads(raw)
                except ValueError:
                    continue
            if isinstance(raw, dict):
                dev_id = raw.get("deviceId") or raw.get("id")
                if dev_id:
                    return str(dev_id), raw.get("houseId")
        return None

    async def detail(self, device_id: str) -> Any:
        """Full detail of one device."""
        return await self.call(f"{API}/device/detail", {"deviceId": device_id})

    async def control(self, device_id: str, code: str, value: Any, house_id: Any = None) -> Any:
        """Send one command (code = value).

        If the cloud refuses it, ask for the home's device list (the cloud's own
        error says "refresh the list and try again") and retry with the home id.
        """
        body: dict[str, Any] = {"deviceId": device_id, "models": [{"code": code, "value": str(value)}]}
        try:
            return await self.call(f"{API}/device/ctrl", body)
        except ThermomaxAuthError:
            raise
        except ThermomaxError as err:
            if house_id is None:
                raise
            _LOGGER.debug("Thermomax: command refused (%s), retrying with home id", err)
        try:
            await self.device_list(house_id, [code])
        except ThermomaxError:
            pass
        body["houseId"] = house_id
        return await self.call(f"{API}/device/ctrl", body)


def _as_list(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            return []
    if isinstance(data, dict):
        for key in ("records", "list", "rows", "data"):
            if isinstance(data.get(key), list):
                return data[key]
        return [data]
    return [d for d in data if isinstance(d, dict)] if isinstance(data, list) else []


def find_value(obj: Any, code: str) -> Any:
    """Find the value of a data point (e.g. onoff1) anywhere in an answer."""
    if isinstance(obj, dict):
        if obj.get("code") == code and "value" in obj:
            return obj["value"]
        if code in obj and not isinstance(obj[code], (dict, list)):
            return obj[code]
        for val in obj.values():
            found = find_value(val, code)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = find_value(item, code)
            if found is not None:
                return found
    return None
