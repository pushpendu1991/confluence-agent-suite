import * as vscode from "vscode";
import { ConfluenceApiClient } from "./confluenceApi.js";

const GROUNDING_PROMPT = `You are a Confluence page content writer integrated into VS Code.

OUTPUT FORMAT:
- Produce content in Confluence Storage Format (XHTML).
- Use valid XHTML tags: <h1>, <h2>, <h3>, <p>, <ul>, <ol>, <li>, <table>, <tr>, <th>, <td>, <code>, <strong>, <em>.
- Do NOT wrap output in markdown code fences.
- Produce ONLY the body content (no <html>, <head>, or <body> wrapper tags).

CONTENT RULES:
- Use professional, clear, concise language.
- Start with a Summary/Overview section.
- Use <h2> for major sections, <h3> for subsections.
- Keep paragraphs short (4-5 sentences max).
- Use bullet lists for unordered items, numbered lists for sequential steps.
- Use tables for comparisons or structured data.
- End with Next Steps or Action Items when applicable.`;

interface PendingPage {
  spaceId: string;
  title: string;
  body: string;
  parentId?: string;
}

export function registerParticipant(context: vscode.ExtensionContext): void {
  const pendingPages = new Map<string, PendingPage>();

  const participant = vscode.chat.createChatParticipant(
    "confluence-copilot.confluence",
    async (
      request: vscode.ChatRequest,
      chatContext: vscode.ChatContext,
      response: vscode.ChatResponseStream,
      token: vscode.CancellationToken
    ) => {
      const command = request.command;

      try {
        switch (command) {
          case "configure":
            await handleConfigure(context, response);
            break;
          case "create":
            await handleCreate(
              context,
              request,
              response,
              token,
              pendingPages
            );
            break;
          case "generate":
            await handleGenerate(request, response, token, pendingPages);
            break;
          case "search":
            await handleSearch(context, request, response);
            break;
          case "list":
            await handleList(context, request, response);
            break;
          case "update":
            await handleUpdate(context, request, response, token);
            break;
          default:
            await handleDefault(
              context,
              request,
              response,
              token,
              pendingPages
            );
            break;
        }
      } catch (error) {
        const message =
          error instanceof Error ? error.message : String(error);
        response.markdown(
          `**Error:** ${message}\n\nIf this is a configuration issue, use \`@confluence /configure\` to set up your connection.`
        );
      }
    }
  );

  participant.iconPath = new vscode.ThemeIcon("book");

  context.subscriptions.push(participant);
}

async function handleConfigure(
  context: vscode.ExtensionContext,
  response: vscode.ChatResponseStream
): Promise<void> {
  const baseUrl = await vscode.window.showInputBox({
    prompt: "Enter your Confluence Cloud base URL",
    placeHolder: "https://myorg.atlassian.net/wiki",
    ignoreFocusOut: true,
  });
  if (!baseUrl) {
    response.markdown("Configuration cancelled.");
    return;
  }

  const authMethod = await vscode.window.showQuickPick(
    [
      { label: "Personal Access Token (PAT)", value: "pat" },
      { label: "Basic Auth (email + API token)", value: "basic" },
    ],
    { placeHolder: "Select authentication method", ignoreFocusOut: true }
  );
  if (!authMethod) {
    response.markdown("Configuration cancelled.");
    return;
  }

  const config = vscode.workspace.getConfiguration("confluenceCopilot");
  await config.update("baseUrl", baseUrl, vscode.ConfigurationTarget.Global);
  await config.update(
    "authMethod",
    authMethod.value,
    vscode.ConfigurationTarget.Global
  );

  if (authMethod.value === "pat") {
    const pat = await vscode.window.showInputBox({
      prompt: "Enter your Confluence Personal Access Token",
      placeHolder: "Your PAT (stored securely)",
      password: true,
      ignoreFocusOut: true,
    });
    if (!pat) {
      response.markdown("Configuration cancelled.");
      return;
    }
    await context.secrets.store("confluenceCopilot.pat", pat);
    response.markdown(
      `**Confluence configured successfully!**\n\n` +
        `- **URL:** ${baseUrl}\n` +
        `- **Auth:** Personal Access Token (stored securely)\n\n` +
        `You can now use \`@confluence /create\`, \`@confluence /search\`, etc.`
    );
  } else {
    const email = await vscode.window.showInputBox({
      prompt: "Enter your Atlassian account email",
      placeHolder: "user@example.com",
      ignoreFocusOut: true,
    });
    if (!email) {
      response.markdown("Configuration cancelled.");
      return;
    }

    const apiToken = await vscode.window.showInputBox({
      prompt: "Enter your Atlassian API token",
      placeHolder: "Your API token (stored securely)",
      password: true,
      ignoreFocusOut: true,
    });
    if (!apiToken) {
      response.markdown("Configuration cancelled.");
      return;
    }

    await config.update("email", email, vscode.ConfigurationTarget.Global);
    await context.secrets.store("confluenceCopilot.apiToken", apiToken);
    response.markdown(
      `**Confluence configured successfully!**\n\n` +
        `- **URL:** ${baseUrl}\n` +
        `- **Email:** ${email}\n` +
        `- **API Token:** stored securely\n\n` +
        `You can now use \`@confluence /create\`, \`@confluence /search\`, etc.`
    );
  }
}

async function handleCreate(
  context: vscode.ExtensionContext,
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream,
  token: vscode.CancellationToken,
  pendingPages: Map<string, PendingPage>
): Promise<void> {
  const client = await ConfluenceApiClient.fromConfig(context);
  const prompt = request.prompt.trim();

  if (!prompt) {
    response.markdown(
      "Please describe what page you want to create.\n\n" +
      "**Example:** `@confluence /create Write a sprint retrospective for Sprint 42 in space DEV`"
    );
    return;
  }

  response.markdown("**Generating page content...** Please wait.\n\n");

  const models = await vscode.lm.selectChatModels({
    vendor: "copilot",
    family: "gpt-4o",
  });

  let model = models[0];
  if (!model) {
    const allModels = await vscode.lm.selectChatModels();
    if (allModels.length === 0) {
      response.markdown(
        "**Error:** No language models available. Please ensure GitHub Copilot is active."
      );
      return;
    }
    model = allModels[0];
  }

  const messages = [
    vscode.LanguageModelChatMessage.User(GROUNDING_PROMPT),
    vscode.LanguageModelChatMessage.User(
      `Create a Confluence wiki page based on this request: ${prompt}\n\n` +
      `Respond with EXACTLY this format:\n` +
      `TITLE: <suggested page title>\n` +
      `SUMMARY: <one-line summary>\n` +
      `---\n` +
      `<page body in Confluence Storage Format (XHTML)>`
    ),
  ];

  const chatResponse = await model.sendRequest(messages, {}, token);

  let fullResponse = "";
  for await (const fragment of chatResponse.text) {
    fullResponse += fragment;
  }

  const { title, summary, body } = parseGeneratedResponse(fullResponse);

  const previewId = `preview-${Date.now()}`;
  pendingPages.set(previewId, {
    spaceId: "",
    title,
    body,
  });

  response.markdown(
    `## 📄 Page Preview\n\n` +
    `**Title:** ${title}\n\n` +
    `**Summary:** ${summary}\n\n` +
    `---\n\n` +
    `### Generated Content Preview:\n\n` +
    `\`\`\`html\n${body.substring(0, 2000)}${body.length > 2000 ? "\n..." : ""}\n\`\`\`\n\n` +
    `---\n\n` +
    `**To create this page**, reply with:\n` +
    `\`@confluence approve ${previewId} space <SPACE_ID>\`\n\n` +
    `**To list available spaces:** \`@confluence /list spaces\`\n\n` +
    `**To regenerate with changes:** \`@confluence /create <your updated prompt>\``
  );
}

async function handleGenerate(
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream,
  token: vscode.CancellationToken,
  pendingPages: Map<string, PendingPage>
): Promise<void> {
  const prompt = request.prompt.trim();
  if (!prompt) {
    response.markdown(
      "Please provide a topic to generate content for.\n\n" +
      "**Example:** `@confluence /generate Onboarding guide for new engineers`"
    );
    return;
  }

  response.markdown("**Generating content outline and body...** Please wait.\n\n");

  const models = await vscode.lm.selectChatModels({
    vendor: "copilot",
    family: "gpt-4o",
  });
  let model = models[0];
  if (!model) {
    const allModels = await vscode.lm.selectChatModels();
    if (allModels.length === 0) {
      response.markdown("**Error:** No language models available.");
      return;
    }
    model = allModels[0];
  }

  const messages = [
    vscode.LanguageModelChatMessage.User(GROUNDING_PROMPT),
    vscode.LanguageModelChatMessage.User(
      `Generate detailed Confluence wiki page content about: ${prompt}\n\n` +
      `Respond with EXACTLY this format:\n` +
      `TITLE: <suggested page title>\n` +
      `SUMMARY: <one-line summary>\n` +
      `SECTIONS: <comma-separated list of sections>\n` +
      `---\n` +
      `<page body in Confluence Storage Format (XHTML)>`
    ),
  ];

  const chatResponse = await model.sendRequest(messages, {}, token);

  let fullResponse = "";
  for await (const fragment of chatResponse.text) {
    fullResponse += fragment;
  }

  const { title, summary, body, sections } =
    parseGeneratedResponseWithSections(fullResponse);

  const previewId = `preview-${Date.now()}`;
  pendingPages.set(previewId, {
    spaceId: "",
    title,
    body,
  });

  const sectionsDisplay =
    sections.length > 0
      ? `**Sections:** ${sections.join(", ")}\n\n`
      : "";

  response.markdown(
    `## 📝 Generated Content Preview\n\n` +
    `**Title:** ${title}\n\n` +
    `**Summary:** ${summary}\n\n` +
    sectionsDisplay +
    `---\n\n` +
    `\`\`\`html\n${body.substring(0, 3000)}${body.length > 3000 ? "\n..." : ""}\n\`\`\`\n\n` +
    `---\n\n` +
    `**Approve and create:** \`@confluence approve ${previewId} space <SPACE_ID>\`\n\n` +
    `**Regenerate:** \`@confluence /generate <updated prompt>\``
  );
}

async function handleSearch(
  context: vscode.ExtensionContext,
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream
): Promise<void> {
  const query = request.prompt.trim();
  if (!query) {
    response.markdown("Please provide a search query.\n\n**Example:** `@confluence /search deployment guide`");
    return;
  }

  const client = await ConfluenceApiClient.fromConfig(context);
  const pages = await client.searchPages(query);

  if (pages.length === 0) {
    response.markdown(`No pages found for **"${query}"**.`);
    return;
  }

  let result = `## Search Results for "${query}"\n\n`;
  for (const page of pages) {
    const url = page._links?.webui || "";
    result += `- **${page.title}** (ID: ${page.id})${url ? ` — [Open](${url})` : ""}\n`;
  }

  response.markdown(result);
}

async function handleList(
  context: vscode.ExtensionContext,
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream
): Promise<void> {
  const prompt = request.prompt.trim().toLowerCase();
  const client = await ConfluenceApiClient.fromConfig(context);

  if (prompt.startsWith("pages") || prompt.startsWith("page")) {
    const spaceIdMatch = prompt.match(/space\s+(\S+)/i);
    if (!spaceIdMatch) {
      response.markdown(
        "Please specify a space ID.\n\n**Example:** `@confluence /list pages in space 12345`"
      );
      return;
    }
    const spaceId = spaceIdMatch[1];
    const pages = await client.getPagesInSpace(spaceId);

    let result = `## Pages in Space ${spaceId}\n\n`;
    for (const page of pages) {
      result += `- **${page.title}** (ID: ${page.id})\n`;
    }
    response.markdown(result || "No pages found.");
    return;
  }

  const spaces = await client.listSpaces();
  let result = "## Confluence Spaces\n\n";
  result += "| Name | Key | ID | Type |\n";
  result += "|------|-----|-----|------|\n";
  for (const space of spaces) {
    result += `| ${space.name} | ${space.key} | ${space.id} | ${space.type} |\n`;
  }
  response.markdown(result);
}

async function handleUpdate(
  context: vscode.ExtensionContext,
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream,
  token: vscode.CancellationToken
): Promise<void> {
  const prompt = request.prompt.trim();
  const pageIdMatch = prompt.match(/page\s+(\d+)/i);

  if (!pageIdMatch) {
    response.markdown(
      "Please specify a page ID.\n\n**Example:** `@confluence /update page 12345 add a section about testing`"
    );
    return;
  }

  const pageId = pageIdMatch[1];
  const updateInstruction = prompt.replace(/page\s+\d+/i, "").trim();

  const client = await ConfluenceApiClient.fromConfig(context);
  const existingPage = await client.getPage(pageId);

  response.markdown(
    `**Generating updated content for "${existingPage.title}"...** Please wait.\n\n`
  );

  const models = await vscode.lm.selectChatModels({
    vendor: "copilot",
    family: "gpt-4o",
  });
  let model = models[0];
  if (!model) {
    const allModels = await vscode.lm.selectChatModels();
    if (allModels.length === 0) {
      response.markdown("**Error:** No language models available.");
      return;
    }
    model = allModels[0];
  }

  const messages = [
    vscode.LanguageModelChatMessage.User(GROUNDING_PROMPT),
    vscode.LanguageModelChatMessage.User(
      `Update the following Confluence page.\n\n` +
      `Current title: ${existingPage.title}\n` +
      `Update instructions: ${updateInstruction}\n\n` +
      `Produce the FULL updated page body in Confluence Storage Format (XHTML). ` +
      `Include all existing content plus the requested changes.`
    ),
  ];

  const chatResponse = await model.sendRequest(messages, {}, token);

  let fullResponse = "";
  for await (const fragment of chatResponse.text) {
    fullResponse += fragment;
  }

  response.markdown(
    `## Updated Content Preview for "${existingPage.title}"\n\n` +
    `\`\`\`html\n${fullResponse.substring(0, 2000)}${fullResponse.length > 2000 ? "\n..." : ""}\n\`\`\`\n\n` +
    `---\n\n` +
    `**To apply this update**, reply with:\n` +
    `\`@confluence confirm-update ${pageId}\`\n\n` +
    `**To cancel:** just ignore this preview.`
  );
}

async function handleDefault(
  context: vscode.ExtensionContext,
  request: vscode.ChatRequest,
  response: vscode.ChatResponseStream,
  token: vscode.CancellationToken,
  pendingPages: Map<string, PendingPage>
): Promise<void> {
  const prompt = request.prompt.trim().toLowerCase();

  if (prompt.startsWith("approve ")) {
    await handleApprove(context, request.prompt.trim(), response, pendingPages);
    return;
  }

  response.markdown(
    `## Confluence Copilot\n\n` +
    `Available commands:\n\n` +
    `| Command | Description |\n` +
    `|---------|-------------|\n` +
    `| \`/create <prompt>\` | Create a new page with AI-generated content |\n` +
    `| \`/generate <topic>\` | Generate content preview for a topic |\n` +
    `| \`/search <query>\` | Search existing pages |\n` +
    `| \`/list spaces\` | List available spaces |\n` +
    `| \`/list pages in space <ID>\` | List pages in a space |\n` +
    `| \`/update page <ID> <changes>\` | Update an existing page |\n` +
    `| \`/configure\` | Set up Confluence connection |\n\n` +
    `**Example:** \`@confluence /create Write a sprint retrospective for Sprint 42\``
  );
}

async function handleApprove(
  context: vscode.ExtensionContext,
  prompt: string,
  response: vscode.ChatResponseStream,
  pendingPages: Map<string, PendingPage>
): Promise<void> {
  const match = prompt.match(/approve\s+(preview-\d+)\s+space\s+(\S+)/i);
  if (!match) {
    response.markdown(
      "**Invalid format.** Use: `@confluence approve <preview-id> space <SPACE_ID>`"
    );
    return;
  }

  const [, previewId, spaceId] = match;
  const pending = pendingPages.get(previewId);

  if (!pending) {
    response.markdown(
      "**Preview not found.** The preview may have expired. Please regenerate with `/create` or `/generate`."
    );
    return;
  }

  const client = await ConfluenceApiClient.fromConfig(context);
  pending.spaceId = spaceId;

  const page = await client.createPage({
    spaceId: pending.spaceId,
    title: pending.title,
    body: pending.body,
    parentId: pending.parentId,
  });

  pendingPages.delete(previewId);

  const config = vscode.workspace.getConfiguration("confluenceCopilot");
  const baseUrl = config.get<string>("baseUrl", "");
  const pageUrl = page._links?.webui
    ? `${baseUrl}${page._links.webui}`
    : `${baseUrl}/wiki/spaces/pages/${page.id}`;

  response.markdown(
    `**Page created successfully!**\n\n` +
    `- **Title:** ${page.title}\n` +
    `- **ID:** ${page.id}\n` +
    `- **Space:** ${spaceId}\n` +
    `- **URL:** [Open in Confluence](${pageUrl})`
  );
}

function parseGeneratedResponse(raw: string): {
  title: string;
  summary: string;
  body: string;
} {
  let title = "Untitled Page";
  let summary = "";
  let body = raw;

  if (raw.includes("---")) {
    const [headerPart, ...bodyParts] = raw.split("---");
    body = bodyParts.join("---").trim();

    for (const line of headerPart.split("\n")) {
      if (line.startsWith("TITLE:")) {
        title = line.slice("TITLE:".length).trim();
      } else if (line.startsWith("SUMMARY:")) {
        summary = line.slice("SUMMARY:".length).trim();
      }
    }
  }

  return { title, summary, body };
}

function parseGeneratedResponseWithSections(raw: string): {
  title: string;
  summary: string;
  sections: string[];
  body: string;
} {
  const result = parseGeneratedResponse(raw);
  let sections: string[] = [];

  if (raw.includes("---")) {
    const headerPart = raw.split("---")[0];
    for (const line of headerPart.split("\n")) {
      if (line.startsWith("SECTIONS:")) {
        sections = line
          .slice("SECTIONS:".length)
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
      }
    }
  }

  return { ...result, sections };
}
