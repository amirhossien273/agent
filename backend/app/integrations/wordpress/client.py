import asyncio
import ipaddress
import logging
import re
import socket
from time import perf_counter
from typing import Self
from urllib.parse import unquote

import httpx

from app.exceptions.domain import AppError

MAX_RESPONSE_BYTES = 8 * 1024 * 1024
logger = logging.getLogger("wordpress_agent.wordpress")


def normalize_url(value: str) -> str:
    try:
        url = httpx.URL(value.strip())
    except (httpx.InvalidURL, ValueError) as error:
        raise AppError(
            422, "invalid_site_url", "Enter a valid HTTPS WordPress URL."
        ) from error
    name = url.host
    if (
        url.scheme != "https"
        or url.port not in (443, None)
        or url.userinfo
        or url.query
        or url.fragment
        or not name
        or "." not in name
        or name == "localhost"
        or name.endswith((".", ".localhost", ".local", ".internal"))
        or re.search(r"[\\\x00-\x20]", unquote(str(url)))
    ):
        raise AppError(
            422, "invalid_site_url", "Enter the canonical HTTPS WordPress URL."
        )
    return str(url).rstrip("/")


def public_address(value: str) -> bool:
    address = ipaddress.ip_address(value)
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped:
            return public_address(str(address.ipv4_mapped))
        if (
            address not in ipaddress.ip_network("2000::/3")
            or address.sixtofour
            or address.teredo
        ):
            return False
    return address.is_global and not address.is_multicast and not address.is_reserved


async def resolve_public(host: str) -> list[str]:
    try:
        entries = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP
            ),
            5,
        )
    except (OSError, TimeoutError) as error:
        raise AppError(
            502, "wordpress_dns", "The WordPress hostname did not resolve."
        ) from error
    addresses = sorted({entry[4][0] for entry in entries})
    if not addresses or any(not public_address(address) for address in addresses):
        raise AppError(
            422,
            "blocked_destination",
            "WordPress must resolve only to public addresses.",
        )
    return addresses


class WordPressClient:
    def __init__(self, base_url: str, username: str, password: str, *, transport=None):
        self.url = httpx.URL(normalize_url(base_url))
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(20, connect=6),
            follow_redirects=False,
            trust_env=False,
            transport=transport,
            auth=httpx.BasicAuth(username, password.replace(" ", "")),
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc) -> None:
        await self.client.aclose()

    async def request(self, method: str, route: str, *, expected: type, **kwargs):
        if not re.fullmatch(r"/(?:wp/v2/[a-z_]+(?:/[1-9][0-9]*|/me)?)?", route):
            raise ValueError("Invalid WordPress route")
        path = self.url.path.rstrip("/") + "/wp-json" + route
        safe_read = method in ("GET", "OPTIONS")
        addresses = await resolve_public(self.url.host)
        for attempt in range(3 if safe_read else 1):
            address = addresses[attempt % len(addresses)]
            host = f"[{address}]" if ":" in address else address
            pinned_url = httpx.URL(f"https://{host}").copy_with(path=path)
            headers = {
                "Host": self.url.netloc.decode("ascii"),
                **kwargs.get("headers", {}),
            }
            options = {**kwargs, "headers": headers}
            start = perf_counter()
            try:
                async with self.client.stream(
                    method,
                    pinned_url,
                    extensions={"sni_hostname": self.url.raw_host.decode("ascii")},
                    **options,
                ) as response:
                    logger.info(
                        "wordpress_response method=%s route=%s status=%s attempt=%s duration_ms=%s",
                        method,
                        route,
                        response.status_code,
                        attempt + 1,
                        round((perf_counter() - start) * 1000),
                    )
                    if response.is_redirect:
                        raise AppError(
                            422,
                            "wordpress_redirect",
                            "WordPress redirected the request. Configure its canonical URL.",
                        )
                    if response.status_code in (401, 403):
                        raise AppError(
                            403,
                            "wordpress_permissions",
                            "WordPress rejected the credentials or account permissions.",
                        )
                    if (
                        response.status_code in (429, 502, 503, 504)
                        and safe_read
                        and attempt < 2
                    ):
                        delay = response.headers.get("retry-after", "")
                        await asyncio.sleep(
                            min(int(delay), 5)
                            if delay.isdigit()
                            else 0.4 * (2**attempt)
                        )
                        continue
                    if response.is_error:
                        if not safe_read and response.status_code >= 500:
                            raise AppError(
                                502,
                                "wordpress_uncertain",
                                "WordPress write outcome is uncertain.",
                            )
                        raise AppError(
                            429
                            if response.status_code == 429
                            else 404
                            if response.status_code == 404
                            else 502,
                            "wordpress_http",
                            f"WordPress returned HTTP {response.status_code}.",
                        )
                    payload = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=65536):
                        payload.extend(chunk)
                        if len(payload) > MAX_RESPONSE_BYTES:
                            raise AppError(
                                502,
                                "wordpress_response",
                                "WordPress response exceeded the size limit.",
                            )
                    try:
                        import json

                        result = json.loads(payload)
                    except (ValueError, UnicodeError) as error:
                        raise AppError(
                            502,
                            "wordpress_response",
                            "WordPress did not return valid JSON.",
                        ) from error
                    if not isinstance(result, expected):
                        raise AppError(
                            502,
                            "wordpress_response",
                            "WordPress response had an unexpected format.",
                        )
                    return result, response.headers
            except httpx.RequestError as error:
                logger.warning(
                    "wordpress_failure method=%s route=%s attempt=%s error_type=%s",
                    method,
                    route,
                    attempt + 1,
                    type(error).__name__,
                )
                if not safe_read:
                    raise AppError(
                        502,
                        "wordpress_uncertain",
                        "WordPress write outcome is uncertain.",
                    ) from error
                if attempt == 2:
                    raise AppError(
                        502, "wordpress_connection", "WordPress did not respond."
                    ) from error
                await asyncio.sleep(0.4 * (2**attempt))

    async def test_connection(self) -> dict:
        user = await self.get_current_user()
        info = await self.get_site_info()
        types = await self.get_post_types()
        return {
            "site_name": info.get("name"),
            "namespaces": info.get("namespaces", []),
            "types": sorted(types),
            "timezone": info.get("timezone_string", ""),
            "authenticated": bool(user.get("id")),
        }

    async def get_site_info(self) -> dict:
        return (await self.request("GET", "/", expected=dict))[0]

    async def get_current_user(self) -> dict:
        return (
            await self.request(
                "GET", "/wp/v2/users/me", expected=dict, params={"_fields": "id"}
            )
        )[0]

    async def get_post_types(self) -> dict:
        return await self.get_one("types")

    async def get_one(
        self, collection: str, item_id: int | None = None, **params
    ) -> dict:
        suffix = f"/{item_id}" if item_id is not None else ""
        return (
            await self.request(
                "GET", f"/wp/v2/{collection}{suffix}", expected=dict, params=params
            )
        )[0]

    async def list_items(
        self, collection: str, *, page: int = 1, per_page: int = 20, **params
    ) -> dict:
        if collection not in {
            "posts",
            "pages",
            "categories",
            "tags",
            "media",
            "search",
        }:
            raise ValueError("Invalid WordPress collection")
        statuses = params.get("status")
        if isinstance(statuses, (list, tuple)):
            params["status"] = ",".join(statuses)
        items, headers = await self.request(
            "GET",
            f"/wp/v2/{collection}",
            expected=list,
            params={"page": page, "per_page": per_page, **params},
        )
        return {
            "items": items,
            "page": page,
            "per_page": per_page,
            "total": int(headers.get("x-wp-total", len(items))),
            "pages": int(headers.get("x-wp-totalpages", 1)),
        }

    async def write(
        self, collection: str, body: dict, item_id: int | None = None
    ) -> dict:
        if collection not in {"posts", "pages", "tags", "categories", "media"}:
            raise ValueError("Invalid WordPress collection")
        suffix = f"/{item_id}" if item_id is not None else ""
        result, _ = await self.request(
            "POST", f"/wp/v2/{collection}{suffix}", expected=dict, json=body
        )
        if type(result.get("id")) is not int or (
            item_id is not None and result["id"] != item_id
        ):
            raise AppError(
                502,
                "wordpress_uncertain",
                "WordPress did not confirm the requested write.",
            )
        return result

    async def trash(self, collection: str, item_id: int) -> dict:
        current = await self.get_one(collection, item_id, context="edit")
        if current.get("status") == "trash":
            return current
        result, _ = await self.request(
            "DELETE",
            f"/wp/v2/{collection}/{item_id}",
            expected=dict,
            params={"force": "false"},
        )
        if result.get("status") != "trash":
            raise AppError(
                502, "wordpress_uncertain", "WordPress did not confirm trash status."
            )
        return result

    async def upload_media(
        self, filename: str, mime: str, data: bytes, metadata: dict
    ) -> dict:
        result, _ = await self.request(
            "POST",
            "/wp/v2/media",
            expected=dict,
            files={"file": (filename, data, mime)},
            data=metadata,
        )
        if type(result.get("id")) is not int:
            raise AppError(
                502,
                "wordpress_uncertain",
                "WordPress did not confirm the media upload.",
            )
        return result

    async def get_posts(self, **params) -> dict:
        return await self.list_items("posts", **params)

    async def get_post(self, item_id: int) -> dict:
        return await self.get_one("posts", item_id)

    async def create_post(self, body: dict) -> dict:
        return await self.write("posts", body)

    async def update_post(self, item_id: int, body: dict) -> dict:
        return await self.write("posts", body, item_id)

    async def trash_post(self, item_id: int) -> dict:
        return await self.trash("posts", item_id)

    async def get_pages(self, **params) -> dict:
        return await self.list_items("pages", **params)

    async def get_page(self, item_id: int) -> dict:
        return await self.get_one("pages", item_id)

    async def create_page(self, body: dict) -> dict:
        return await self.write("pages", body)

    async def update_page(self, item_id: int, body: dict) -> dict:
        return await self.write("pages", body, item_id)

    async def trash_page(self, item_id: int) -> dict:
        return await self.trash("pages", item_id)

    async def get_categories(self, **params) -> dict:
        return await self.list_items("categories", **params)

    async def create_category(self, body: dict) -> dict:
        return await self.write("categories", body)

    async def get_tags(self, **params) -> dict:
        return await self.list_items("tags", **params)

    async def create_tag(self, body: dict) -> dict:
        return await self.write("tags", body)

    async def get_media(self, **params) -> dict:
        return await self.list_items("media", **params)

    async def update_media(self, item_id: int, body: dict) -> dict:
        return await self.write("media", body, item_id)

    async def search_content(self, search: str, **params) -> dict:
        return await self.list_items("search", search=search, **params)
