from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Space(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    key: str
    name: str
    type: str = "global"
    status: str = "current"
    homepage_id: str | None = Field(default=None, alias="homepageId")


class PageVersion(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    created_at: str = Field(alias="createdAt")
    message: str = ""
    number: int
    minor_edit: bool = Field(default=False, alias="minorEdit")
    author_id: str = Field(default="", alias="authorId")


class PageBody(BaseModel):
    storage: dict | None = None
    atlas_doc_format: dict | None = Field(default=None, alias="atlas_doc_format")


class PageLinks(BaseModel):
    webui: str = ""
    editui: str = ""
    tinyui: str = ""


class Page(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    status: str = "current"
    title: str
    space_id: str = Field(alias="spaceId")
    parent_id: str | None = Field(default=None, alias="parentId")
    parent_type: str = Field(default="page", alias="parentType")
    author_id: str = Field(default="", alias="authorId")
    version: PageVersion | None = None
    body: PageBody | None = None
    links: PageLinks | None = Field(default=None, alias="_links")

    @property
    def web_url(self) -> str:
        if self.links and self.links.webui:
            return self.links.webui
        return ""


class CreatePageRequest(BaseModel):
    space_id: str
    title: str
    body: str
    parent_id: str | None = None
    status: str = "current"
    representation: str = "storage"

    def to_api_payload(self) -> dict:
        payload: dict = {
            "spaceId": self.space_id,
            "status": self.status,
            "title": self.title,
            "body": {
                "representation": self.representation,
                "value": self.body,
            },
        }
        if self.parent_id:
            payload["parentId"] = self.parent_id
        return payload


class UpdatePageRequest(BaseModel):
    page_id: str
    title: str | None = None
    body: str | None = None
    version_number: int
    status: str = "current"
    representation: str = "storage"

    def to_api_payload(self) -> dict:
        payload: dict = {
            "id": self.page_id,
            "status": self.status,
            "version": {
                "number": self.version_number,
                "message": "Updated via Confluence Agent",
            },
        }
        if self.title:
            payload["title"] = self.title
        if self.body:
            payload["body"] = {
                "representation": self.representation,
                "value": self.body,
            }
        return payload


class ContentGenerationRequest(BaseModel):
    topic: str
    style: str = "professional"
    sections: list[str] | None = None
    additional_instructions: str = ""
    grounding_rules: str = ""


class GeneratedContent(BaseModel):
    title: str
    body: str
    sections: list[str] = Field(default_factory=list)
    summary: str = ""
