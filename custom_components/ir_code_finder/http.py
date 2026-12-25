"""REST API views for IR Code Finder."""
from __future__ import annotations

import logging
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_BASE, CATEGORIES, DOMAIN, RAW_BASE

_LOGGER = logging.getLogger(__name__)

# Commands preferred for a first test, in order.
TEST_PREFERENCE = [
    "on", "off", "power", "turnOn", "turnOff", "toggle",
    "volumeUp", "volumeDown", "mute",
]


def async_register_views(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_views_registered"):
        return
    hass.data[f"{DOMAIN}_views_registered"] = True
    for view in (CategoriesView, FilesView, FileView, SendView, RegisterView):
        hass.http.register_view(view)


def _admin_check(request: web.Request):
    user = request.get("hass_user")
    if user is None or not user.is_admin:
        return web.json_response({"message": "Admin required"}, status=403)
    return None


def _cfg(hass: HomeAssistant) -> dict | None:
    return hass.data.get(DOMAIN)


async def _fetch_json(hass: HomeAssistant, url: str) -> Any:
    session = async_get_clientsession(hass)
    async with session.get(url, timeout=30) as resp:
        resp.raise_for_status()
        return await resp.json(content_type=None)


def _flatten_commands(commands: Any, prefix: str = "") -> dict[str, str]:
    """Flatten nested SmartIR command dicts to name -> base64 (first of lists)."""
    out: dict[str, str] = {}
    if isinstance(commands, dict):
        for key, value in commands.items():
            name = f"{prefix}/{key}" if prefix else str(key)
            if isinstance(value, str):
                out[name] = value
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, str):
                        out[name] = item
                        break
                    if isinstance(item, dict):
                        out.update(_flatten_commands(item, name))
            elif isinstance(value, dict):
                out.update(_flatten_commands(value, name))
    return out


async def async_get_code_file(hass: HomeAssistant, category: str, code: str):
    cfg = _cfg(hass)
    cache = cfg["cache"] if cfg else {}
    key = f"file:{category}:{code}"
    if key not in cache:
        try:
            data = await _fetch_json(hass, f"{RAW_BASE}/{category}/{code}.json")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Failed to fetch SmartIR code file")
            return None
        commands = _flatten_commands(data.get("commands", {}))
        test = next(
            (name for name in TEST_PREFERENCE if name in commands),
            next(iter(commands), None),
        )
        cache[key] = {
            "category": category,
            "code": code,
            "manufacturer": data.get("manufacturer", ""),
            "models": data.get("supportedModels", []),
            "controller": data.get("supportedController", ""),
            "encoding": data.get("commandsEncoding", ""),
            "command_names": sorted(commands),
            "test_command": test,
            "_commands": commands,
        }
    return cache[key]


class RegisterView(HomeAssistantView):
    url = "/api/ir_code_finder/register"
    name = "api:ir_code_finder:register"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        if err := _admin_check(request):
            return err
        hass: HomeAssistant = request.app["hass"]
        cfg = _cfg(hass)
        if not cfg:
            return self.json({"message": "Integration not set up"}, status_code=503)
        try:
            body = await request.json()
        except Exception:
            return self.json({"message": "Invalid JSON"}, status_code=400)
        category = body.get("category")
        code = str(body.get("code", ""))
        device_name = str(body.get("name", "")).strip()
        if not device_name:
            return self.json({"message": "Device name required"}, status_code=400)
        if category not in CATEGORIES or not code.isdigit():
            return self.json({"message": "Unknown file"}, status_code=404)
        data = await async_get_code_file(hass, category, code)
        if not data:
            return self.json({"message": "Failed to fetch code file"}, status_code=502)
        if data["encoding"].lower() != "base64":
            return self.json(
                {"message": f"Unsupported encoding: {data['encoding']}"},
                status_code=400,
            )
        try:
            path = await hass.async_add_executor_job(
                _write_broadlink_codes, hass, device_name, data["_commands"]
            )
        except Exception as exc:  # noqa: BLE001
            _LOGGER.exception("Failed to register Broadlink codes")
            return self.json(
                {"message": f"{type(exc).__name__}: {exc}"}, status_code=502
            )
        # Reload the Broadlink entry so the new codes are usable immediately.
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(hass)
        entity = registry.async_get(cfg["remote_entity"])
        if entity and entity.config_entry_id:
            await hass.config_entries.async_reload(entity.config_entry_id)
        return self.json(
            {"registered": {"name": device_name, "category": category, "code": code},
             "path": path}
        )


def _write_broadlink_codes(hass: HomeAssistant, device_name: str, commands: dict) -> str:
    """Add commands to the Broadlink learned-codes storage file."""
    import glob
    import json
    import os

    storage_dir = hass.config.path(".storage")
    files = sorted(glob.glob(os.path.join(storage_dir, "broadlink_remote_*_codes")))
    if not files:
        raise FileNotFoundError("Broadlink codes storage file not found")
    path = files[0]
    with open(path, encoding="utf-8") as f:
        store = json.load(f)
    store.setdefault("data", {})[device_name] = dict(commands)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False)
    os.replace(tmp, path)
    return path


class CategoriesView(HomeAssistantView):
    url = "/api/ir_code_finder/categories"
    name = "api:ir_code_finder:categories"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        if err := _admin_check(request):
            return err
        hass: HomeAssistant = request.app["hass"]
        cfg = _cfg(hass)
        return self.json(
            {
                "categories": CATEGORIES,
                "remote_entity": cfg["remote_entity"] if cfg else None,
            }
        )


class FilesView(HomeAssistantView):
    url = "/api/ir_code_finder/files/{category}"
    name = "api:ir_code_finder:files"
    requires_auth = True

    async def get(self, request: web.Request, category: str) -> web.Response:
        if err := _admin_check(request):
            return err
        if category not in CATEGORIES:
            return self.json({"message": "Unknown category"}, status_code=404)
        hass: HomeAssistant = request.app["hass"]
        cfg = _cfg(hass)
        cache = cfg["cache"] if cfg else {}
        key = f"files:{category}"
        if key not in cache:
            try:
                listing = await _fetch_json(hass, f"{API_BASE}/{category}")
            except Exception as exc:  # noqa: BLE001
                _LOGGER.exception("Failed to list SmartIR codes")
                return self.json(
                    {"message": f"{type(exc).__name__}: {exc}"}, status_code=502
                )
            cache[key] = [
                item["name"][:-5]
                for item in listing
                if item.get("name", "").endswith(".json")
            ]
        return self.json({"category": category, "codes": cache[key]})


class FileView(HomeAssistantView):
    url = "/api/ir_code_finder/file/{category}/{code}"
    name = "api:ir_code_finder:file"
    requires_auth = True

    async def get(
        self, request: web.Request, category: str, code: str
    ) -> web.Response:
        if err := _admin_check(request):
            return err
        if category not in CATEGORIES or not code.isdigit():
            return self.json({"message": "Unknown file"}, status_code=404)
        hass: HomeAssistant = request.app["hass"]
        data = await async_get_code_file(hass, category, code)
        if not data:
            return self.json({"message": "Failed to fetch code file"}, status_code=502)
        result = {k: v for k, v in data.items() if not k.startswith("_")}
        return self.json(result)


class SendView(HomeAssistantView):
    url = "/api/ir_code_finder/send"
    name = "api:ir_code_finder:send"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        if err := _admin_check(request):
            return err
        hass: HomeAssistant = request.app["hass"]
        cfg = _cfg(hass)
        if not cfg:
            return self.json({"message": "Integration not set up"}, status_code=503)
        try:
            body = await request.json()
        except Exception:
            return self.json({"message": "Invalid JSON"}, status_code=400)
        category = body.get("category")
        code = str(body.get("code", ""))
        command_name = body.get("command")
        if category not in CATEGORIES or not code.isdigit():
            return self.json({"message": "Unknown file"}, status_code=404)
        # Ensure the file is cached (reuse FileView logic via direct fetch).
        cache = cfg["cache"]
        key = f"file:{category}:{code}"
        if key not in cache:
            view = FileView()
            resp = await view.get(request, category, code)
            if resp.status != 200:
                return resp
        commands = cache[key]["_commands"]
        if command_name not in commands:
            return self.json({"message": "Unknown command"}, status_code=404)
        if cache[key]["encoding"].lower() != "base64":
            return self.json(
                {"message": f"Unsupported encoding: {cache[key]['encoding']}"},
                status_code=400,
            )
        try:
            await hass.services.async_call(
                "remote",
                "send_command",
                {
                    "entity_id": cfg["remote_entity"],
                    "command": f"b64:{commands[command_name]}",
                },
                blocking=True,
            )
        except Exception as exc:  # noqa: BLE001
            _LOGGER.exception("Failed to send IR command")
            return self.json(
                {"message": f"{type(exc).__name__}: {exc}"}, status_code=502
            )
        return self.json(
            {
                "sent": True,
                "category": category,
                "code": code,
                "command": command_name,
                "manufacturer": cache[key]["manufacturer"],
                "models": cache[key]["models"],
            }
        )
