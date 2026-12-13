"""Client for Noxa's public API v1 (https://github.com/xenix13/Noxa/blob/main/docs/api.md).

Only /api/v1/ is used: those addresses and their fields never change within v1.
"""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp


class NoxaError(Exception):
    """The server could not be reached or gave an unexpected answer."""


class NoxaAuthError(NoxaError):
    """The API key is missing, wrong or was deleted."""


class NoxaNotNoxa(NoxaError):
    """The address answers, but it is not a Noxa server (or one older than 5.0)."""


class NoxaClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, api_key: str, verify_ssl: bool = True) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._key = api_key
        self._ssl = None if verify_ssl else False

    async def _get(self, path: str, auth: bool = True) -> Any:
        headers = {"X-Api-Key": self._key} if auth else {}
        try:
            async with asyncio.timeout(15):
                async with self._session.get(self.url + path, headers=headers, ssl=self._ssl) as r:
                    if r.status == 401:
                        raise NoxaAuthError("invalid API key")
                    if r.status == 404 and not auth:
                        raise NoxaNotNoxa(f"{self.url} has no Noxa API v1")
                    if r.status != 200:
                        raise NoxaError(f"HTTP {r.status} on {path}")
                    return await r.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            raise NoxaError(str(e) or type(e).__name__) from e

    async def info(self) -> dict:
        data = await self._get("/api/v1/info", auth=False)
        if not isinstance(data, dict) or data.get("name") != "Noxa" or not data.get("api_version"):
            raise NoxaNotNoxa(f"{self.url} is not a Noxa server")
        return data

    async def me(self) -> dict:
        return await self._get("/api/v1/me")

    async def stats(self) -> dict:
        return await self._get("/api/v1/stats")

    async def sessions(self) -> list:
        return await self._get("/api/v1/sessions")

    async def recent(self, limit: int = 10) -> list:
        return await self._get(f"/api/v1/recent?limit={limit}")
