from __future__ import annotations

from openai import OpenAI

from confluence_core.models import ContentGenerationRequest, GeneratedContent

SYSTEM_PROMPT_TEMPLATE = """You are a technical content writer that produces Confluence wiki pages.

OUTPUT FORMAT:
- Produce content in Confluence Storage Format (XHTML).
- Use valid XHTML tags: <h1>, <h2>, <h3>, <p>, <ul>, <ol>, <li>,
  <table>, <tr>, <th>, <td>, <code>, <strong>, <em>,
  <ac:structured-macro> where appropriate.
- Do NOT wrap the output in markdown code fences.
- Produce ONLY the body content (no <html>, <head>, or <body> wrapper tags).

CONTENT RULES:
{grounding_rules}

STYLE: {style}
"""

GENERATE_PROMPT_TEMPLATE = """Create a Confluence wiki page about the following topic:

TOPIC: {topic}
{sections_instruction}
{additional_instructions}

Respond with EXACTLY this format:
TITLE: <suggested page title>
SUMMARY: <one-line summary of the page>
SECTIONS: <comma-separated list of section headings used>
---
<page body in Confluence Storage Format (XHTML)>"""


class ContentGenerator:
    """Generates Confluence page content using OpenAI."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self._client = OpenAI(api_key=api_key)
        self._model = model

    def generate(self, request: ContentGenerationRequest) -> GeneratedContent:
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
            grounding_rules=request.grounding_rules or "Use professional, clear, concise language.",
            style=request.style,
        )

        sections_instruction = ""
        if request.sections:
            sections_instruction = (
                f"\nOrganize the content with these sections: {', '.join(request.sections)}"
            )

        additional = ""
        if request.additional_instructions:
            additional = f"\nAdditional instructions: {request.additional_instructions}"

        user_prompt = GENERATE_PROMPT_TEMPLATE.format(
            topic=request.topic,
            sections_instruction=sections_instruction,
            additional_instructions=additional,
        )

        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=4000,
        )

        raw = response.choices[0].message.content or ""
        return self._parse_response(raw)

    def generate_outline(self, topic: str, grounding_rules: str = "") -> list[str]:
        system_prompt = (
            "You are a content planner. Given a topic, suggest a list of section headings "
            "for a Confluence wiki page. Return ONLY a JSON array of strings.\n"
            f"Grounding rules: {grounding_rules or 'Use professional structure.'}"
        )

        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Topic: {topic}"},
            ],
            temperature=0.7,
            max_tokens=500,
        )

        import json

        raw = response.choices[0].message.content or "[]"
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return [line.strip("- ").strip() for line in raw.splitlines() if line.strip()]

    @staticmethod
    def _parse_response(raw: str) -> GeneratedContent:
        title = ""
        summary = ""
        sections: list[str] = []
        body = raw

        if "---" in raw:
            header_part, body = raw.split("---", 1)
            body = body.strip()

            for line in header_part.strip().splitlines():
                if line.startswith("TITLE:"):
                    title = line[len("TITLE:"):].strip()
                elif line.startswith("SUMMARY:"):
                    summary = line[len("SUMMARY:"):].strip()
                elif line.startswith("SECTIONS:"):
                    raw_sections = line[len("SECTIONS:"):].strip()
                    sections = [s.strip() for s in raw_sections.split(",") if s.strip()]

        return GeneratedContent(
            title=title,
            body=body,
            sections=sections,
            summary=summary,
        )
