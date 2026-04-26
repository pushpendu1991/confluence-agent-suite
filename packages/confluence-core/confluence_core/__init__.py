from confluence_core.client import ConfluenceClient
from confluence_core.models import (
    ContentGenerationRequest,
    CreatePageRequest,
    GeneratedContent,
    Page,
    Space,
    UpdatePageRequest,
)

__all__ = [
    "ConfluenceClient",
    "ContentGenerationRequest",
    "CreatePageRequest",
    "GeneratedContent",
    "Page",
    "Space",
    "UpdatePageRequest",
]

try:
    from confluence_core.content_generator import ContentGenerator  # noqa: F401

    __all__.append("ContentGenerator")
except ImportError:
    pass
