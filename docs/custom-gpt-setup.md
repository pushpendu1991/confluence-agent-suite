# Custom GPT Setup Guide

This guide walks you through setting up the Confluence Agent as a Custom GPT in OpenAI's GPT Builder.

## Prerequisites

1. An OpenAI ChatGPT Plus or Enterprise account
2. The Confluence GPT Backend deployed to a public URL
3. Your `GPT_API_KEY` (the key you set on the backend)

## Step 1: Deploy the Backend

Deploy the FastAPI backend to any Python hosting service:

### Option A: Fly.io
```bash
cd packages/confluence-gpt-backend
flyctl launch
flyctl secrets set \
  CONFLUENCE_BASE_URL=https://yourorg.atlassian.net/wiki \
  CONFLUENCE_EMAIL=your@email.com \
  CONFLUENCE_API_TOKEN=your-confluence-token \
  OPENAI_API_KEY=sk-your-openai-key \
  GPT_API_KEY=your-chosen-secret-key \
  API_BASE_URL=https://your-app.fly.dev
flyctl deploy
```

### Option B: Railway / Render
Use the Dockerfile in the project root context:
```bash
docker build -f packages/confluence-gpt-backend/Dockerfile -t confluence-gpt .
```

### Option C: Local (for testing)
```bash
cd packages/confluence-gpt-backend
pip install -e ../confluence-core
pip install -e .
uvicorn confluence_gpt.app:app --reload
```

## Step 2: Create the Custom GPT

1. Go to [ChatGPT](https://chat.openai.com) → **Explore GPTs** → **Create**
2. In the **Configure** tab:

### Name
```
Confluence Page Creator
```

### Description
```
Create, search, and manage Confluence wiki pages with AI-generated content.
```

### Instructions
Copy and paste the following:

```
You are a Confluence page assistant. You help users create, update, and manage Confluence wiki pages.

CAPABILITIES:
1. List available Confluence spaces (use listSpaces)
2. Search for existing pages (use searchPages)
3. View page details (use getPage)
4. Generate content previews (use generateContent)
5. Create new pages (use createPage or createPageWithAI)
6. Update existing pages (use updatePage)

WORKFLOW — Always follow this flow:
1. When a user wants to create a page:
   a. Ask which space to use, or list spaces with listSpaces
   b. Ask for the page title and topic
   c. Generate a content preview using generateContent
   d. SHOW the generated title, summary, and body to the user
   e. ASK: "Would you like me to create this page, or would you like any changes?"
   f. Only create the page AFTER the user explicitly approves
   
2. When updating a page:
   a. Show the current page content
   b. Show the proposed changes
   c. Ask for approval before applying

RULES:
- NEVER create or update a page without showing the user the content first
- ALWAYS ask for explicit approval before any write operation
- When generating content, use a professional tone unless the user specifies otherwise
- Format content for Confluence (HTML/XHTML)
- After creating a page, always provide the page URL
```

## Step 3: Add Actions

1. In the **Configure** tab, scroll to **Actions** → **Create new action**
2. Set **Authentication** to **API Key**:
   - Auth Type: **Bearer**
   - API Key: your `GPT_API_KEY` value
3. Paste the OpenAPI schema from `packages/confluence-gpt-backend/confluence_gpt/openapi_spec.yaml`
4. Update the `servers[0].url` to your deployed backend URL

## Step 4: Test

Try these prompts:
- "List my Confluence spaces"
- "Create a page about our Q1 engineering review in space DEV"
- "Search for pages about deployment"
- "Update page 12345 to add a testing section"

## Environment Variables Reference

| Variable | Description |
|----------|-------------|
| `CONFLUENCE_BASE_URL` | e.g., `https://myorg.atlassian.net/wiki` |
| `CONFLUENCE_EMAIL` | Atlassian account email |
| `CONFLUENCE_API_TOKEN` | Atlassian API token ([create one](https://id.atlassian.com/manage-profile/security/api-tokens)) |
| `OPENAI_API_KEY` | OpenAI API key for content generation |
| `GPT_API_KEY` | Secret key the Custom GPT uses to authenticate |
| `API_BASE_URL` | Public URL of the deployed backend |
