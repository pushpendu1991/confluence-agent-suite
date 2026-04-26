"""Tests for ConfluenceClient using httpx mock."""


import pytest
from pytest_httpx import HTTPXMock

from confluence_core.client import ConfluenceAPIError, ConfluenceClient


@pytest.fixture
def client():
    c = ConfluenceClient(
        base_url="https://test.atlassian.net/wiki",
        email="test@example.com",
        api_token="test-token",
    )
    yield c
    c.close()


def test_list_spaces(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        url="https://test.atlassian.net/wiki/api/v2/spaces?limit=25",
        json={
            "results": [
                {
                    "id": "1",
                    "key": "DEV",
                    "name": "Development",
                    "type": "global",
                    "status": "current",
                }
            ]
        },
    )
    spaces = client.list_spaces()
    assert len(spaces) == 1
    assert spaces[0].key == "DEV"
    assert spaces[0].name == "Development"


def test_get_page(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        url="https://test.atlassian.net/wiki/api/v2/pages/123?body-format=storage",
        json={
            "id": "123",
            "title": "Test Page",
            "spaceId": "1",
            "status": "current",
            "parentType": "page",
            "authorId": "user1",
            "version": {
                "createdAt": "2024-01-01",
                "number": 1,
                "minorEdit": False,
                "authorId": "user1",
            },
        },
    )
    page = client.get_page("123")
    assert page.id == "123"
    assert page.title == "Test Page"


def test_create_page(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        url="https://test.atlassian.net/wiki/api/v2/pages",
        method="POST",
        json={
            "id": "456",
            "title": "New Page",
            "spaceId": "1",
            "status": "current",
            "parentType": "page",
            "authorId": "user1",
        },
    )
    from confluence_core.models import CreatePageRequest

    req = CreatePageRequest(
        space_id="1",
        title="New Page",
        body="<p>Hello</p>",
    )
    page = client.create_page(req)
    assert page.id == "456"
    assert page.title == "New Page"


def test_delete_page(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        url="https://test.atlassian.net/wiki/api/v2/pages/123",
        method="DELETE",
        status_code=204,
    )
    client.delete_page("123")


def test_api_error(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        url="https://test.atlassian.net/wiki/api/v2/pages/999?body-format=storage",
        status_code=404,
        json={"message": "Page not found"},
    )
    with pytest.raises(ConfluenceAPIError) as exc_info:
        client.get_page("999")
    assert exc_info.value.status_code == 404


def test_pat_auth_header():
    c = ConfluenceClient(
        base_url="https://test.atlassian.net/wiki",
        pat="my-personal-access-token",
    )
    assert c._auth_header == "Bearer my-personal-access-token"
    c.close()


def test_basic_auth_header():
    c = ConfluenceClient(
        base_url="https://test.atlassian.net/wiki",
        email="test@example.com",
        api_token="test-token",
    )
    assert c._auth_header.startswith("Basic ")
    c.close()


def test_no_auth_raises():
    with pytest.raises(ValueError, match="Provide either"):
        ConfluenceClient(base_url="https://test.atlassian.net/wiki")


def test_get_pages_in_space(httpx_mock: HTTPXMock, client: ConfluenceClient):
    httpx_mock.add_response(
        json={
            "results": [
                {
                    "id": "10",
                    "title": "Page A",
                    "spaceId": "1",
                    "status": "current",
                    "parentType": "page",
                    "authorId": "user1",
                },
                {
                    "id": "11",
                    "title": "Page B",
                    "spaceId": "1",
                    "status": "current",
                    "parentType": "page",
                    "authorId": "user1",
                },
            ]
        },
    )
    pages = client.get_pages_in_space("1")
    assert len(pages) == 2
    assert pages[0].title == "Page A"
