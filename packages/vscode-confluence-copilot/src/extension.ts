import * as vscode from "vscode";
import { registerParticipant } from "./participant.js";

export function activate(context: vscode.ExtensionContext): void {
  registerParticipant(context);

  context.subscriptions.push(
    vscode.commands.registerCommand(
      "confluenceCopilot.setApiToken",
      async () => {
        const token = await vscode.window.showInputBox({
          prompt: "Enter your Atlassian API token",
          placeHolder: "Your API token",
          password: true,
          ignoreFocusOut: true,
        });
        if (token) {
          await context.secrets.store("confluenceCopilot.apiToken", token);
          vscode.window.showInformationMessage(
            "Confluence API token saved securely."
          );
        }
      }
    )
  );

  context.subscriptions.push(
    vscode.commands.registerCommand(
      "confluenceCopilot.configure",
      async () => {
        const baseUrl = await vscode.window.showInputBox({
          prompt: "Confluence Cloud base URL",
          placeHolder: "https://myorg.atlassian.net/wiki",
          ignoreFocusOut: true,
        });
        if (!baseUrl) {
          return;
        }

        const email = await vscode.window.showInputBox({
          prompt: "Atlassian account email",
          placeHolder: "user@example.com",
          ignoreFocusOut: true,
        });
        if (!email) {
          return;
        }

        const apiToken = await vscode.window.showInputBox({
          prompt: "Atlassian API token",
          password: true,
          ignoreFocusOut: true,
        });
        if (!apiToken) {
          return;
        }

        const config =
          vscode.workspace.getConfiguration("confluenceCopilot");
        await config.update(
          "baseUrl",
          baseUrl,
          vscode.ConfigurationTarget.Global
        );
        await config.update(
          "email",
          email,
          vscode.ConfigurationTarget.Global
        );
        await context.secrets.store("confluenceCopilot.apiToken", apiToken);

        vscode.window.showInformationMessage(
          "Confluence Copilot configured successfully!"
        );
      }
    )
  );
}

export function deactivate(): void {
  // cleanup if needed
}
