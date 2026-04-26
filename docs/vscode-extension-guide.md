# VS Code Confluence Copilot — Setup Guide

## Prerequisites

- VS Code 1.93+
- GitHub Copilot extension installed and active
- Confluence Cloud account with a **Personal Access Token (PAT)** or email + API token

## Installation

### From Source (Development)

```bash
cd packages/vscode-confluence-copilot
npm install
npm run compile
npm run package
# Install the generated .vsix file:
code --install-extension vscode-confluence-copilot-0.1.0.vsix
```

### From Marketplace (once published)
Search for "Confluence Copilot" in the VS Code Extensions panel.

## Configuration

### Option 1: Using the Chat Command (recommended)
1. Open Copilot Chat (Ctrl+Shift+I)
2. Type: `@confluence /configure`
3. Select your auth method (PAT recommended) and follow the prompts

### Option 2: Using VS Code Settings
1. Open Settings (Ctrl+,)
2. Search for "Confluence Copilot"
3. Set **Base URL** (e.g., `https://myorg.atlassian.net/wiki`)
4. Set **Auth Method** — `pat` (default) or `basic`
5. Run command palette (Ctrl+Shift+P):
   - For PAT: "Confluence Copilot: Set Personal Access Token (PAT)"
   - For Basic Auth: Set **Email** in settings, then "Confluence Copilot: Set API Token (Basic Auth)"

## Usage

Open the Copilot Chat panel and use `@confluence` with these commands:

### Create a Page
```
@confluence /create Write a sprint retrospective for Sprint 42
```
The AI generates content using your Copilot model (GPT-4o, Claude, Gemini, etc.) and shows a preview. Approve it to create the page.

### Generate Content Only
```
@confluence /generate Onboarding guide for new engineers
```
Generates and previews content without creating a page.

### Search Pages
```
@confluence /search deployment procedures
```

### List Spaces
```
@confluence /list spaces
```

### List Pages in a Space
```
@confluence /list pages in space 12345
```

### Update a Page
```
@confluence /update page 12345 add a section about testing best practices
```

## How It Works

1. The extension registers a **Chat Participant** named `@confluence`
2. When invoked, it uses the **VS Code Language Model API** (`vscode.lm.selectChatModels()`) to access whatever model is configured in Copilot — this is model-agnostic
3. Content is generated using the grounding rules defined in `CONTENT_GROUNDING.md`
4. A preview is always shown before creating/updating pages
5. The Confluence API is called directly from the extension using `fetch`

## Model Agnostic

This extension does **not** depend on any specific AI model. It uses VS Code's Language Model API, which works with any model available through GitHub Copilot:
- GPT-4o
- Claude (Anthropic)
- Gemini (Google)
- Any future models added to Copilot

## Security

- PATs and API tokens are stored securely using VS Code's `SecretStorage` API
- Credentials are never logged or sent anywhere except to the Confluence API
- The extension communicates directly with your Confluence instance
