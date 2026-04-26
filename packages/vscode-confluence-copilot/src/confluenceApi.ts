import * as vscode from "vscode";

export interface ConfluenceSpace {
  id: string;
  key: string;
  name: string;
  type: string;
  status: string;
}

export interface ConfluencePage {
  id: string;
  title: string;
  spaceId: string;
  status: string;
  _links?: {
    webui?: string;
    editui?: string;
  };
}

export interface CreatePagePayload {
  spaceId: string;
  title: string;
  body: string;
  parentId?: string;
  status?: string;
}

export interface UpdatePagePayload {
  pageId: string;
  title?: string;
  body?: string;
  versionNumber: number;
}

export class ConfluenceApiClient {
  private baseUrl: string;
  private authHeader: string;

  constructor(
    baseUrl: string,
    auth: { pat: string } | { email: string; apiToken: string }
  ) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
    if ("pat" in auth) {
      this.authHeader = `Bearer ${auth.pat}`;
    } else {
      const credentials = Buffer.from(
        `${auth.email}:${auth.apiToken}`
      ).toString("base64");
      this.authHeader = `Basic ${credentials}`;
    }
  }

  static async fromConfig(
    context: vscode.ExtensionContext
  ): Promise<ConfluenceApiClient> {
    const config = vscode.workspace.getConfiguration("confluenceCopilot");
    const baseUrl = config.get<string>("baseUrl", "");
    const authMethod = config.get<string>("authMethod", "pat");
    const pat = await context.secrets.get("confluenceCopilot.pat");
    const email = config.get<string>("email", "");
    const apiToken = await context.secrets.get("confluenceCopilot.apiToken");

    if (!baseUrl) {
      throw new Error(
        "Confluence is not configured. Use @confluence /configure to set up your connection."
      );
    }

    if (authMethod === "pat" && pat) {
      return new ConfluenceApiClient(baseUrl, { pat });
    }

    if (email && apiToken) {
      return new ConfluenceApiClient(baseUrl, { email, apiToken });
    }

    throw new Error(
      "Confluence auth not configured. Use @confluence /configure to set up PAT or Basic Auth."
    );
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown
  ): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    const headers: Record<string, string> = {
      Authorization: this.authHeader,
      "Content-Type": "application/json",
      Accept: "application/json",
    };

    const options: RequestInit = { method, headers };
    if (body) {
      options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(
        `Confluence API error ${response.status}: ${errorText}`
      );
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json() as Promise<T>;
  }

  async listSpaces(limit = 25): Promise<ConfluenceSpace[]> {
    const data = await this.request<{ results: ConfluenceSpace[] }>(
      "GET",
      `/api/v2/spaces?limit=${limit}`
    );
    return data.results;
  }

  async getPagesInSpace(
    spaceId: string,
    limit = 25
  ): Promise<ConfluencePage[]> {
    const data = await this.request<{ results: ConfluencePage[] }>(
      "GET",
      `/api/v2/spaces/${spaceId}/pages?limit=${limit}`
    );
    return data.results;
  }

  async getPage(pageId: string): Promise<ConfluencePage> {
    return this.request<ConfluencePage>(
      "GET",
      `/api/v2/pages/${pageId}?body-format=storage`
    );
  }

  async createPage(payload: CreatePagePayload): Promise<ConfluencePage> {
    const apiPayload: Record<string, unknown> = {
      spaceId: payload.spaceId,
      status: payload.status || "current",
      title: payload.title,
      body: {
        representation: "storage",
        value: payload.body,
      },
    };
    if (payload.parentId) {
      apiPayload.parentId = payload.parentId;
    }
    return this.request<ConfluencePage>("POST", "/api/v2/pages", apiPayload);
  }

  async updatePage(payload: UpdatePagePayload): Promise<ConfluencePage> {
    const apiPayload: Record<string, unknown> = {
      id: payload.pageId,
      status: "current",
      version: {
        number: payload.versionNumber,
        message: "Updated via Confluence Copilot",
      },
    };
    if (payload.title) {
      apiPayload.title = payload.title;
    }
    if (payload.body) {
      apiPayload.body = {
        representation: "storage",
        value: payload.body,
      };
    }
    return this.request<ConfluencePage>(
      "PUT",
      `/api/v2/pages/${payload.pageId}`,
      apiPayload
    );
  }

  async searchPages(query: string, limit = 10): Promise<ConfluencePage[]> {
    const cql = encodeURIComponent(
      `type=page AND (title~"${query}" OR text~"${query}")`
    );
    const data = await this.request<{
      results: Array<{ content: ConfluencePage }>;
    }>("GET", `/rest/api/search?cql=${cql}&limit=${limit}`);
    return data.results
      .filter((r) => r.content)
      .map((r) => r.content);
  }
}
