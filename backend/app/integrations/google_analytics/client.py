"""Read-only Google analytics integration with fixed, trusted service endpoints."""

import asyncio
import math
import re
from datetime import timedelta
from urllib.parse import quote, urlsplit

import httpx
import jwt

from app.core.security import now
from app.exceptions.domain import AppError

TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPES = "https://www.googleapis.com/auth/analytics.readonly https://www.googleapis.com/auth/webmasters.readonly"
PAGE_LIMIT = 100


def numeric(value):
    try:
        number = float(value)
        if math.isfinite(number):
            return number
    except (ValueError, TypeError):
        pass
    raise AppError(502, "google_response", "Google returned invalid metric data.")


def site_filter(site_url):
    site = urlsplit(site_url)
    root = re.escape(f"{site.scheme}://{site.netloc}{site.path.rstrip('/')}")
    return "^" + root + r"(/|[?]|$)"


class GoogleAnalyticsClient:
    def __init__(self, client_email, private_key):
        self.email = client_email
        self.key = private_key
        self.http = httpx.AsyncClient(
            timeout=20, follow_redirects=False, trust_env=False
        )
        self.token = None
        self.semaphore = asyncio.Semaphore(3)

    async def __aenter__(self):
        try:
            issued = now()
            assertion = jwt.encode(
                {
                    "iss": self.email,
                    "scope": SCOPES,
                    "aud": TOKEN_URL,
                    "iat": issued,
                    "exp": issued + timedelta(minutes=45),
                },
                self.key,
                algorithm="RS256",
            )
            result = await self.request(
                TOKEN_URL,
                form={
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": assertion,
                },
            )
            self.token = result.get("access_token")
            if not self.token:
                raise AppError(
                    502, "google_auth", "Google did not return an access token."
                )
            return self
        except BaseException:
            await self.http.aclose()
            raise

    async def __aexit__(self, *_):
        await self.http.aclose()

    async def request(self, url, *, body=None, form=None):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            async with self.semaphore:
                response = await self.http.post(
                    url, json=body, data=form, headers=headers
                )
        except httpx.RequestError as error:
            raise AppError(
                502, "google_connection", "Could not connect to Google Analytics."
            ) from error
        if response.status_code in {401, 403}:
            raise AppError(
                422,
                "google_permissions",
                "Google denied access. Check the service account and property permissions.",
            )
        if response.status_code == 429:
            raise AppError(
                429, "google_quota", "Google's analytics quota was reached. Try later."
            )
        if not response.is_success:
            raise AppError(
                502,
                "google_request",
                "Google rejected the analytics request. Check API activation, property and credentials.",
            )
        try:
            result = response.json()
            if isinstance(result, dict):
                return result
        except ValueError:
            pass
        raise AppError(502, "google_response", "Google returned an invalid response.")

    async def search(self, property_name, site_url, start, end, *, pages=False):
        url = f"https://www.googleapis.com/webmasters/v3/sites/{quote(property_name, safe='')}/searchAnalytics/query"
        body = {
            "startDate": start,
            "endDate": end,
            "dataState": "final",
            "type": "web",
            "dimensionFilterGroups": [
                {
                    "filters": [
                        {
                            "dimension": "page",
                            "operator": "includingRegex",
                            "expression": site_filter(site_url),
                        }
                    ]
                }
            ],
            "dimensions": ["page"] if pages else [],
            "rowLimit": PAGE_LIMIT if pages else 1,
        }
        result = await self.request(url, body=body)
        rows = result.get("rows", [])

        def parse(row):
            return {
                key: numeric(row[key])
                for key in ("clicks", "impressions", "ctr", "position")
            }

        # An empty result means no returned data, not evidence of zero traffic.
        if not pages:
            return parse(rows[0]) if rows else None
        return {
            "rows": [
                {"page": row["keys"][0], **parse(row)}
                for row in rows
                if row.get("keys")
            ],
            "limited": len(rows) >= PAGE_LIMIT,
            "coverage_note": "Search Console may return only top rows.",
        }

    async def analytics(self, property_id, site_url, start, end, *, pages=False):
        url = f"https://analyticsdata.googleapis.com/v1beta/properties/{property_id}:runReport"
        site = urlsplit(site_url)
        filters = [
            {
                "filter": {
                    "fieldName": "hostName",
                    "stringFilter": {
                        "matchType": "EXACT",
                        "value": site.hostname,
                        "caseSensitive": False,
                    },
                }
            }
        ]
        if site.path.rstrip("/"):
            filters.append(
                {
                    "filter": {
                        "fieldName": "landingPage",
                        "stringFilter": {
                            "matchType": "FULL_REGEXP",
                            "value": re.escape(site.path.rstrip("/")) + r"(/.*)?",
                            "caseSensitive": True,
                        },
                    }
                }
            )
        dimension_filter = (
            filters[0] if len(filters) == 1 else {"andGroup": {"expressions": filters}}
        )
        fields = ["sessions", "activeUsers", "keyEvents"]
        body = {
            "dateRanges": [{"startDate": start, "endDate": end}],
            "metrics": [{"name": name} for name in fields],
            "dimensionFilter": dimension_filter,
            "limit": str(PAGE_LIMIT if pages else 1),
        }
        if pages:
            body["dimensions"] = [{"name": "landingPage"}]
            body["orderBys"] = [{"metric": {"metricName": "sessions"}, "desc": True}]
        result = await self.request(url, body=body)
        rows = result.get("rows", [])

        def parse(row):
            values = row.get("metricValues", [])
            if len(values) != len(fields):
                raise AppError(
                    502,
                    "google_response",
                    "Google Analytics returned incomplete metrics.",
                )
            return {
                field: numeric(value.get("value"))
                for field, value in zip(fields, values, strict=True)
            }

        if not pages:
            return parse(rows[0]) if rows else None
        return {
            "rows": [
                {"page": row["dimensionValues"][0]["value"], **parse(row)}
                for row in rows
                if row.get("dimensionValues")
            ],
            "limited": result.get("rowCount", len(rows)) > len(rows),
            "coverage_note": "Top landing pages; Google may apply thresholds.",
        }
