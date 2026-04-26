from __future__ import annotations

import base64
from typing import Any

import httpx

from confluence_core.models import (
    CreatePageRequest,
    Page,
    Space,
    UpdatePageRequest,
)


class ConfluenceAPIError(Exception):
    def __init__(self, status_code: int, message: str, response_body: Any = None):
        self.status_code = status_code
        self.response_body = response_body
        super().__init__(f"Confluence API error {status_code}: {message}")


class ConfluenceClient:
    """Client for Confluence Cloud REST API v2.

    Supports two authentication methods:
    - **PAT (Personal Access Token)**: Pass ``pat`` only.
      Sent as ``Bearer <pat>`` in the Authorization header.
    - **Basic Auth**: Pass ``email`` and ``api_token``.
      Sent as ``Basic base64(email:api_token)``.

    At least one method must be provided. PAT takes precedence if both are set.
    """

    def __init__(
        self,
        base_url: str,
        pat: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        self._auth_header = self._build_auth_header(
            pat=pat, email=email, api_token=api_token
        )
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": self._auth_header,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=timeout,
        )

    @staticmethod
    def _build_auth_header(
        pat: str | None = None,
        email: str | None = None,
        api_token: str | None = None,
    ) -> str:
        if pat:
            return f"Bearer {pat}"
        if email and api_token:
            credentials = base64.b64encode(
                f"{email}:{api_token}".encode()
            ).decode()
            return f"Basic {credentials}"
        raise ValueError(
            "Provide either 'pat' (Personal Access Token) "
            "or both 'email' and 'api_token' for Basic Auth."
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        response = self._client.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                body = response.json()
            except Exception:
                body = response.text
            raise ConfluenceAPIError(response.status_code, str(body), body)
        if response.status_code == 204:
            return {}
        return response.json()

    def list_spaces(self, limit: int = 25, cursor: str | None = None) -> list[Space]:
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        data = self._request("GET", "/api/v2/spaces", params=params)
        return [Space(**s) for s in data.get("results", [])]

    def get_space(self, space_id: str) -> Space:
        data = self._request("GET", f"/api/v2/spaces/{space_id}")
        return Space(**data)

    def get_pages_in_space(
        self,
        space_id: str,
        limit: int = 25,
        sort: str = "-modified-date",
        body_format: str | None = None,
    ) -> list[Page]:
        params: dict[str, Any] = {"limit": limit, "sort": sort}
        if body_format:
            params["body-format"] = body_format
        data = self._request("GET", f"/api/v2/spaces/{space_id}/pages", params=params)
        return [Page(**p) for p in data.get("results", [])]

    def get_page(self, page_id: str, body_format: str = "storage") -> Page:
        params: dict[str, Any] = {"body-format": body_format}
        data = self._request("GET", f"/api/v2/pages/{page_id}", params=params)
        return Page(**data)

    def create_page(self, request: CreatePageRequest) -> Page:
        data = self._request("POST", "/api/v2/pages", json=request.to_api_payload())
        return Page(**data)

    def update_page(self, request: UpdatePageRequest) -> Page:
        data = self._request(
            "PUT",
            f"/api/v2/pages/{request.page_id}",
            json=request.to_api_payload(),
        )
        return Page(**data)

    def delete_page(self, page_id: str) -> None:
        self._request("DELETE", f"/api/v2/pages/{page_id}")

    def search_pages(self, query: str, limit: int = 10) -> list[Page]:
        cql = f'type=page AND (title~"{query}" OR text~"{query}")'
        params: dict[str, Any] = {"cql": cql, "limit": limit}
        data = self._request("GET", "/rest/api/search", params=params)
        pages = []
        for result in data.get("results", []):
            content = result.get("content", {})
            if content:
                try:
                    expandable = content.get("_expandable", {})
                    space_fallback = expandable.get("space", "").split("/")[-1]
                    space_id = content.get("spaceId", space_fallback)
                    pages.append(Page(
                        id=str(content["id"]),
                        title=content.get("title", ""),
                        spaceId=space_id,
                        status=content.get("status", "current"),
                    ))
                except Exception:
                    continue
        return pages

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> ConfluenceClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
