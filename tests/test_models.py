"""Tests for confluence_core models."""

from confluence_core.models import (
    CreatePageRequest,
    GeneratedContent,
    Page,
    Space,
    UpdatePageRequest,
)


def test_space_from_dict():
    data = {
        "id": "123",
        "key": "DEV",
        "name": "Development",
        "type": "global",
        "status": "current",
        "homepageId": "456",
    }
    space = Space(**data)
    assert space.id == "123"
    assert space.key == "DEV"
    assert space.name == "Development"
    assert space.homepage_id == "456"


def test_page_from_dict():
    data = {
        "id": "789",
        "title": "Test Page",
        "spaceId": "123",
        "status": "current",
        "parentId": "456",
        "parentType": "page",
        "authorId": "user1",
        "version": {
            "createdAt": "2024-01-01",
            "message": "",
            "number": 1,
            "minorEdit": False,
            "authorId": "user1",
        },
        "_links": {
            "webui": "/spaces/DEV/pages/789",
            "editui": "/edit/789",
            "tinyui": "/x/abc",
        },
    }
    page = Page(**data)
    assert page.id == "789"
    assert page.title == "Test Page"
    assert page.space_id == "123"
    assert page.parent_id == "456"
    assert page.version is not None
    assert page.version.number == 1
    assert page.web_url == "/spaces/DEV/pages/789"


def test_create_page_request_payload():
    req = CreatePageRequest(
        space_id="123",
        title="New Page",
        body="<p>Hello world</p>",
        parent_id="456",
    )
    payload = req.to_api_payload()
    assert payload["spaceId"] == "123"
    assert payload["title"] == "New Page"
    assert payload["body"]["value"] == "<p>Hello world</p>"
    assert payload["body"]["representation"] == "storage"
    assert payload["parentId"] == "456"


def test_create_page_request_payload_no_parent():
    req = CreatePageRequest(
        space_id="123",
        title="Root Page",
        body="<p>Content</p>",
    )
    payload = req.to_api_payload()
    assert "parentId" not in payload


def test_update_page_request_payload():
    req = UpdatePageRequest(
        page_id="789",
        title="Updated Title",
        body="<p>Updated content</p>",
        version_number=2,
    )
    payload = req.to_api_payload()
    assert payload["id"] == "789"
    assert payload["title"] == "Updated Title"
    assert payload["body"]["value"] == "<p>Updated content</p>"
    assert payload["version"]["number"] == 2


def test_update_page_request_partial():
    req = UpdatePageRequest(
        page_id="789",
        version_number=3,
    )
    payload = req.to_api_payload()
    assert "title" not in payload
    assert "body" not in payload
    assert payload["version"]["number"] == 3


def test_generated_content():
    content = GeneratedContent(
        title="Test",
        body="<p>Body</p>",
        sections=["Intro", "Details"],
        summary="A test page",
    )
    assert content.title == "Test"
    assert content.sections == ["Intro", "Details"]
