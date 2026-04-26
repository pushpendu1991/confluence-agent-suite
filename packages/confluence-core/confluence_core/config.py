from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings


class ConfluenceConfig(BaseSettings):
    confluence_base_url: str = ""
    confluence_pat: str = ""
    confluence_email: str = ""
    confluence_api_token: str = ""
    openai_api_key: str = ""

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


DEFAULT_GROUNDING_FILE = Path(__file__).parent.parent.parent.parent / "CONTENT_GROUNDING.md"


def load_grounding_rules(path: Path | None = None) -> str:
    target = path or DEFAULT_GROUNDING_FILE
    if target.exists():
        return target.read_text(encoding="utf-8")
    return ""
