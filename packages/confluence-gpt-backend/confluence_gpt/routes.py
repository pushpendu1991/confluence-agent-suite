from __future__ import annotations

import os

from confluence_core.client import ConfluenceClient
from confluence_core.models import (
    CreatePageRequest,
    UpdatePageRequest,
)
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter()


def verify_api_key(authorization: str = Header(...)) -> str:
    expected = os.getenv("GPT_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=500, detail="GPT_API_KEY not configured on server")

    token = authorization.replace("Bearer ", "").strip()
    if token != expected:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return token


def get_confluence_client() -> ConfluenceClient:
    base_url = os.getenv("CONFLUENCE_BASE_URL", "")
    pat = os.getenv("CONFLUENCE_PAT", "")
    email = os.getenv("CONFLUENCE_EMAIL", "")
    api_token = os.getenv("CONFLUENCE_API_TOKEN", "")

    if not base_url:
        raise HTTPException(
            status_code=500,
            detail="CONFLUENCE_BASE_URL not configured.",
        )
    if not pat and not (email and api_token):
        raise HTTPException(
            status_code=500,
            detail=(
                "Confluence auth not configured. "
                "Set CONFLUENCE_PAT, or both CONFLUENCE_EMAIL "
                "and CONFLUENCE_API_TOKEN."
            ),
        )
    return ConfluenceClient(
        base_url=base_url,
        pat=pat or None,
        email=email or None,
        api_token=api_token or None,
    )


# --- Request/Response Models ---


class ListSpacesResponse(BaseModel):
    spaces: list[SpaceInfo] = []


class SpaceInfo(BaseModel):
    id: str
    key: str
    name: str
    type: str


class PageInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    title: str
    space_id: str = Field(alias="spaceId")
    status: str
    web_url: str = ""


class ListPagesResponse(BaseModel):
    pages: list[PageInfo] = []


class CreatePageBody(BaseModel):
    space_id: str = Field(description="The ID of the Confluence space")
    title: str = Field(description="Page title")
    body: str = Field(description="Page body in HTML/XHTML format")
    parent_id: str | None = Field(default=None, description="Optional parent page ID")


class UpdatePageBody(BaseModel):
    title: str | None = Field(default=None, description="New page title")
    body: str | None = Field(default=None, description="New page body in HTML/XHTML format")


class CreatedPageResponse(BaseModel):
    id: str
    title: str
    space_id: str
    web_url: str
    message: str


class SearchQuery(BaseModel):
    query: str = Field(description="Search query text")
    limit: int = Field(default=10, description="Max results to return")


# --- Endpoints ---


ListSpacesResponse.model_rebuild()


@router.get("/spaces", response_model=ListSpacesResponse, operation_id="listSpaces")
async def list_spaces(_: str = Depends(verify_api_key)) -> ListSpacesResponse:
    """List all available Confluence spaces."""
    client = get_confluence_client()
    try:
        spaces = client.list_spaces()
        return ListSpacesResponse(
            spaces=[
                SpaceInfo(id=s.id, key=s.key, name=s.name, type=s.type) for s in spaces
            ]
        )
    finally:
        client.close()


@router.get(
    "/spaces/{space_id}/pages",
    response_model=ListPagesResponse,
    operation_id="listPagesInSpace",
)
async def list_pages_in_space(
    space_id: str, _: str = Depends(verify_api_key)
) -> ListPagesResponse:
    """List pages in a specific Confluence space."""
    client = get_confluence_client()
    try:
        pages = client.get_pages_in_space(space_id)
        return ListPagesResponse(
            pages=[
                PageInfo(
                    id=p.id,
                    title=p.title,
                    spaceId=p.space_id,
                    status=p.status,
                    web_url=p.web_url,
                )
                for p in pages
            ]
        )
    finally:
        client.close()


@router.get("/pages/{page_id}", response_model=PageInfo, operation_id="getPage")
async def get_page(page_id: str, _: str = Depends(verify_api_key)) -> PageInfo:
    """Get a specific Confluence page by ID."""
    client = get_confluence_client()
    try:
        p = client.get_page(page_id)
        return PageInfo(
            id=p.id,
            title=p.title,
            spaceId=p.space_id,
            status=p.status,
            web_url=p.web_url,
        )
    finally:
        client.close()


@router.post("/pages/search", response_model=ListPagesResponse, operation_id="searchPages")
async def search_pages(body: SearchQuery, _: str = Depends(verify_api_key)) -> ListPagesResponse:
    """Search for Confluence pages by keyword."""
    client = get_confluence_client()
    try:
        pages = client.search_pages(body.query, limit=body.limit)
        return ListPagesResponse(
            pages=[
                PageInfo(
                    id=p.id,
                    title=p.title,
                    spaceId=p.space_id,
                    status=p.status,
                    web_url=p.web_url,
                )
                for p in pages
            ]
        )
    finally:
        client.close()


@router.post("/pages", response_model=CreatedPageResponse, operation_id="createPage")
async def create_page(
    body: CreatePageBody, _: str = Depends(verify_api_key)
) -> CreatedPageResponse:
    """Create a new Confluence page with provided content."""
    client = get_confluence_client()
    try:
        request = CreatePageRequest(
            space_id=body.space_id,
            title=body.title,
            body=body.body,
            parent_id=body.parent_id,
        )
        page = client.create_page(request)
        base_url = os.getenv("CONFLUENCE_BASE_URL", "")
        web_url = f"{base_url}{page.web_url}" if page.web_url else ""
        return CreatedPageResponse(
            id=page.id,
            title=page.title,
            space_id=page.space_id,
            web_url=web_url,
            message=f"Page '{page.title}' created successfully.",
        )
    finally:
        client.close()


@router.put("/pages/{page_id}", response_model=CreatedPageResponse, operation_id="updatePage")
async def update_page(
    page_id: str,
    body: UpdatePageBody,
    _: str = Depends(verify_api_key),
) -> CreatedPageResponse:
    """Update an existing Confluence page."""
    client = get_confluence_client()
    try:
        existing = client.get_page(page_id)
        version_number = (existing.version.number + 1) if existing.version else 2

        request = UpdatePageRequest(
            page_id=page_id,
            title=body.title,
            body=body.body,
            version_number=version_number,
        )
        page = client.update_page(request)
        base_url = os.getenv("CONFLUENCE_BASE_URL", "")
        web_url = f"{base_url}{page.web_url}" if page.web_url else ""
        return CreatedPageResponse(
            id=page.id,
            title=page.title,
            space_id=page.space_id,
            web_url=web_url,
            message=f"Page '{page.title}' updated successfully.",
        )
    finally:
        client.close()



