from __future__ import annotations

import os

from confluence_core.client import ConfluenceClient
from confluence_core.config import load_grounding_rules
from confluence_core.content_generator import ContentGenerator
from confluence_core.models import (
    ContentGenerationRequest,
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
    email = os.getenv("CONFLUENCE_EMAIL", "")
    api_token = os.getenv("CONFLUENCE_API_TOKEN", "")

    if not all([base_url, email, api_token]):
        raise HTTPException(
            status_code=500,
            detail=(
                "Confluence credentials not configured. "
                "Set CONFLUENCE_BASE_URL, CONFLUENCE_EMAIL, CONFLUENCE_API_TOKEN."
            ),
        )
    return ConfluenceClient(
        base_url=base_url, email=email, api_token=api_token
    )


def get_content_generator() -> ContentGenerator:
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY not configured on server")
    model = os.getenv("OPENAI_MODEL", "gpt-4o")
    return ContentGenerator(api_key=api_key, model=model)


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


class CreatePageWithAIBody(BaseModel):
    space_id: str = Field(description="The ID of the Confluence space")
    topic: str = Field(description="Topic or description for AI to write about")
    title: str | None = Field(
        default=None,
        description="Optional custom title (AI generates one if omitted)",
    )
    style: str = Field(
        default="professional",
        description="Writing style: professional, casual, technical",
    )
    sections: list[str] | None = Field(
        default=None,
        description="Optional list of section headings to include",
    )
    parent_id: str | None = Field(default=None, description="Optional parent page ID")


class UpdatePageBody(BaseModel):
    title: str | None = Field(default=None, description="New page title")
    body: str | None = Field(default=None, description="New page body in HTML/XHTML format")


class GenerateContentBody(BaseModel):
    topic: str = Field(description="Topic to generate content about")
    style: str = Field(default="professional", description="Writing style")
    sections: list[str] | None = Field(default=None, description="Optional section headings")
    additional_instructions: str = Field(
        default="",
        description="Extra instructions for content generation",
    )


class GeneratedContentResponse(BaseModel):
    title: str
    summary: str
    sections: list[str]
    body: str
    message: str = "Content generated. Review and approve before creating a page."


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


@router.post("/pages/ai", response_model=CreatedPageResponse, operation_id="createPageWithAI")
async def create_page_with_ai(
    body: CreatePageWithAIBody, _: str = Depends(verify_api_key)
) -> CreatedPageResponse:
    """Generate content with AI and create a Confluence page. The AI will generate the content
    based on the topic, and the page will be created in the specified space. Always show the
    generated content to the user for approval before calling this endpoint."""
    grounding_rules = load_grounding_rules()
    generator = get_content_generator()
    client = get_confluence_client()

    try:
        gen_request = ContentGenerationRequest(
            topic=body.topic,
            style=body.style,
            sections=body.sections,
            grounding_rules=grounding_rules,
        )
        generated = generator.generate(gen_request)

        title = body.title or generated.title
        request = CreatePageRequest(
            space_id=body.space_id,
            title=title,
            body=generated.body,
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
            message=f"Page '{page.title}' created with AI-generated content.",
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


@router.post(
    "/generate",
    response_model=GeneratedContentResponse,
    operation_id="generateContent",
)
async def generate_content(
    body: GenerateContentBody, _: str = Depends(verify_api_key)
) -> GeneratedContentResponse:
    """Generate Confluence page content using AI. Returns a preview for the user to review
    before creating the page. Always present this content to the user and ask for approval."""
    grounding_rules = load_grounding_rules()
    generator = get_content_generator()

    gen_request = ContentGenerationRequest(
        topic=body.topic,
        style=body.style,
        sections=body.sections,
        additional_instructions=body.additional_instructions,
        grounding_rules=grounding_rules,
    )
    generated = generator.generate(gen_request)

    return GeneratedContentResponse(
        title=generated.title,
        summary=generated.summary,
        sections=generated.sections,
        body=generated.body,
    )
