# Content Generation Grounding Rules

This file controls how AI-generated Confluence page content is structured, styled, and formatted.
Edit these rules to match your organization's documentation standards.

## Tone & Voice

- Use **professional, clear, and concise** language.
- Avoid jargon unless the audience is technical.
- Prefer active voice over passive voice.
- Be direct — avoid filler phrases like "It should be noted that..." or "In order to...".

## Page Structure

- Every page MUST have a clear **title** (generated as an `<h1>` only if not set as the Confluence page title). 
- Use `<h2>` for major sections, `<h3>` for subsections. Do not skip heading levels.
- Start with a **Summary / Overview** section (2–3 sentences) before detailed content.
- Keep a table of contents always after the Summary / Overview section.
- End with a **Next Steps** or **Action Items** section when applicable.

## Formatting Rules

- Use **bullet lists** (`<ul>`) for unordered items and **numbered lists** (`<ol>`) for sequential steps.
- Use **tables** (`<table>`) for comparisons, matrices, or structured data.
- Use `<code>` for inline code references and `<ac:structured-macro ac:name="code">` for code blocks.
- Use **bold** (`<strong>`) for key terms on first use, not for emphasis throughout.
- Keep paragraphs short — no more than 4–5 sentences each.

## Content Quality

- Be factual. Do not fabricate statistics, dates, or references.
- If the topic requires specific data that isn't provided, use placeholder text like `[INSERT DATA]`.
- Include context: explain *why* something matters, not just *what* it is.
- Ensure content is self-contained — a reader should understand the page without external context.

## Sections to Include (defaults, can be overridden per request)

For **technical documents**: Overview, Background, Architecture/Design, Implementation Details, Testing, Deployment, References.

For **meeting notes**: Date & Attendees, Agenda, Discussion Points, Decisions Made, Action Items.

For **project updates**: Summary, Progress Since Last Update, Current Status, Blockers/Risks, Next Steps.

For **how-to guides**: Overview, Prerequisites, Step-by-Step Instructions, Troubleshooting, Related Resources.

## Confluence-Specific

- Use Confluence Storage Format (XHTML) for output.
- Use `<ac:structured-macro ac:name="info">` for informational callouts.
- Use `<ac:structured-macro ac:name="warning">` for warning callouts.
- Use `<ac:structured-macro ac:name="note">` for note callouts.
- Use `<ac:structured-macro ac:name="toc" />` at the top for pages with 4+ sections.
