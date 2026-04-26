"""Tests for ContentGenerator response parsing."""

from confluence_core.content_generator import ContentGenerator


def test_parse_response_with_header():
    raw = """TITLE: Sprint 42 Retrospective
SUMMARY: A review of Sprint 42 achievements and areas for improvement.
SECTIONS: Overview, What Went Well, What Could Improve, Action Items
---
<h2>Overview</h2>
<p>Sprint 42 was a productive sprint focused on the new dashboard feature.</p>
<h2>What Went Well</h2>
<ul>
<li>Delivered dashboard MVP on time</li>
<li>Improved test coverage by 15%</li>
</ul>"""

    result = ContentGenerator._parse_response(raw)
    assert result.title == "Sprint 42 Retrospective"
    assert result.summary == "A review of Sprint 42 achievements and areas for improvement."
    assert "Overview" in result.sections
    assert "Action Items" in result.sections
    assert "<h2>Overview</h2>" in result.body


def test_parse_response_without_header():
    raw = "<h2>Simple Page</h2><p>Just some content.</p>"
    result = ContentGenerator._parse_response(raw)
    assert result.title == ""
    assert result.body == raw


def test_parse_response_with_multiple_separators():
    raw = """TITLE: Test
SUMMARY: Testing
---
<p>Content with --- dashes in it</p>
---
<p>More content</p>"""

    result = ContentGenerator._parse_response(raw)
    assert result.title == "Test"
    assert "---" in result.body
    assert "<p>More content</p>" in result.body
