# Confluence Agent Suite

A monorepo containing tools to create and manage Confluence pages with AI-powered content generation, integrated into VS Code (GitHub Copilot) and OpenAI Custom GPTs.

## Packages

| Package | Description |
|---------|-------------|
| [`confluence-core`](packages/confluence-core/) | Shared Python library — Confluence REST API v2 client (PAT & Basic Auth) |
| [`vscode-confluence-copilot`](packages/vscode-confluence-copilot/) | VS Code extension — GitHub Copilot Chat Participant (`@confluence`) |
| [`confluence-gpt-backend`](packages/confluence-gpt-backend/) | FastAPI backend + OpenAPI spec for OpenAI Custom GPT Actions |

## Features

- **Create Confluence pages** with AI-generated or manually provided content
- **Preview before publish** — AI generates content, you review and approve before page creation
- **Model-agnostic** — VS Code extension works with any Copilot model (GPT-4o, Claude, Gemini, etc.)
- **Content grounding** — Customizable [`CONTENT_GROUNDING.md`](CONTENT_GROUNDING.md) controls AI output style, structure, and formatting
- **Search & manage** — Search pages, list spaces, update existing pages

## Quick Start

### 1. Confluence Core (Python Library)

```bash
cd packages/confluence-core
pip install -e .
```

```python
from confluence_core import ConfluenceClient
from confluence_core.models import CreatePageRequest

# Option 1: PAT authentication (recommended)
client = ConfluenceClient(
    base_url="https://myorg.atlassian.net/wiki",
    pat="your-personal-access-token"
)

# Option 2: Basic Auth (email + API token)
client = ConfluenceClient(
    base_url="https://myorg.atlassian.net/wiki",
    email="user@example.com",
    api_token="your-api-token"
)

# Create page
page = client.create_page(CreatePageRequest(
    space_id="12345",
    title="Q1 Engineering Review",
    body="<h2>Summary</h2><p>...</p>"
))
print(f"Page created: {page.web_url}")
```

### 2. VS Code Extension

```bash
cd packages/vscode-confluence-copilot
npm install && npm run compile && npm run package
code --install-extension vscode-confluence-copilot-0.1.0.vsix
```

Then in Copilot Chat:
```
@confluence /configure
@confluence /create Write a sprint retrospective for Sprint 42
```

See the full [VS Code Extension Guide](docs/vscode-extension-guide.md).

### 3. Custom GPT

1. Deploy the backend:
```bash
cd packages/confluence-gpt-backend
pip install -e ../confluence-core && pip install -e .
uvicorn confluence_gpt.app:app --reload
```

2. Create a Custom GPT in [ChatGPT](https://chat.openai.com) using the [setup guide](docs/custom-gpt-setup.md).

## Content Grounding

The [`CONTENT_GROUNDING.md`](CONTENT_GROUNDING.md) file controls how AI generates content:

- **Tone & Voice** — Professional, concise, active voice
- **Page Structure** — Required sections, heading hierarchy
- **Formatting Rules** — Lists, tables, code blocks, callouts
- **Content Quality** — Factual, self-contained, with placeholders for missing data
- **Templates** — Default sections for different document types (technical docs, meeting notes, project updates, how-to guides)

Edit this file to match your organization's documentation standards.

## Approval Workflow

Content is **never published without review**:

1. You request a page (topic, style, sections)
2. AI generates a preview (title, summary, body)
3. You review and approve (or request changes)
4. Only then is the page created in Confluence

This works across all interfaces:
- **VS Code**: Preview shown in chat → type `approve` command to publish
- **Custom GPT**: GPT shows draft → asks "Should I create this page?"
- **Python API**: `generate()` returns content → you call `create_page()` separately

## Environment Variables

| Variable | Used By | Description |
|----------|---------|-------------|
| `CONFLUENCE_BASE_URL` | All | e.g., `https://myorg.atlassian.net/wiki` |
| `CONFLUENCE_PAT` | All | Personal Access Token ([create one](https://id.atlassian.com/manage-profile/security/api-tokens)) — **recommended** |
| `CONFLUENCE_EMAIL` | All | Atlassian account email (Basic Auth only) |
| `CONFLUENCE_API_TOKEN` | All | Atlassian API token (Basic Auth only) |
| `GPT_API_KEY` | GPT Backend | Secret key for Custom GPT authentication |

> **Note:** Set either `CONFLUENCE_PAT` alone, or both `CONFLUENCE_EMAIL` + `CONFLUENCE_API_TOKEN`. PAT takes precedence if both are set.

## Development

### Run Tests
```bash
cd packages/confluence-core
pip install -e ".[dev]"
pytest ../../tests/ -v
```

### Lint
```bash
ruff check packages/confluence-core/ packages/confluence-gpt-backend/ tests/
```

### Build VS Code Extension
```bash
cd packages/vscode-confluence-copilot
npm install && npm run compile
```

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  User Interfaces                 │
├─────────────────┬───────────────┬───────────────┤
│   VS Code       │  Custom GPT   │  Python SDK   │
│   @confluence   │  (ChatGPT)    │  (direct)     │
│   Chat Participant│             │               │
├─────────────────┼───────────────┤               │
│ Uses Copilot LM │  FastAPI      │               │
│ (model-agnostic)│  Backend      │               │
├─────────────────┴───────────────┴───────────────┤
│              confluence-core                     │
│    ┌──────────────────┐                          │
│    │ ConfluenceClient │  PAT / Basic Auth         │
│    │ (REST API v2)    │                           │
│    └──────────────────┘                          │
├─────────────────────────────────────────────────┤
│         Confluence Cloud REST API v2             │
└─────────────────────────────────────────────────┘
```

## License

MIT
