"""An archive with no issues is a normal state, and a broken one is not (#4)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from pipeline import paths, store
from pipeline.cli import app
from pipeline.models import Bibliography, Headline, Issue, Item, ScanMeta
from pipeline.render import site


def _publish() -> None:
    day = date(2026, 8, 11)
    item = Item(work_key="arxiv:2608.00001", first_published=day,
                bibliography=Bibliography(title="A Paper"))
    store.save_item(item, today=day)
    store.save_issue(Issue(date=day, items=[item.work_key],
                           headline=Headline(present=True, work_key=item.work_key, line="A line."),
                           scan_meta=ScanMeta(items_published=1, unreadable_count=0)))


def test_an_empty_archive_builds_and_says_the_review_was_skipped(repo):
    result = CliRunner().invoke(app, ["site"])
    assert result.exit_code == 0, result.output
    assert "[SKIPPED] review" in result.output and "no issue has been published" in result.output
    assert not (paths.DOCS / "design-review.html").exists()
    assert (paths.ROOT / "site" / "robots.txt").read_text() == "User-agent: *\nDisallow: /\n"


def test_every_link_on_an_empty_site_leads_somewhere(repo):
    import re

    CliRunner().invoke(app, ["site"])
    root = paths.ROOT / "site"
    pages = sorted(root.glob("*.html"))
    assert {p.name for p in pages} == {"index.html", "archive.html", "api.html"}
    for page in pages:
        for href in re.findall(r'href="(?!https?:|mailto:|#)([^"#]+)"', page.read_text(encoding="utf-8")):
            assert (root / href).exists(), f"{page.name} -> {href}"


def test_an_empty_site_describes_itself_in_sentences(repo):
    CliRunner().invoke(app, ["site"])
    for name in ("index.html", "archive.html"):
        html = (paths.ROOT / "site" / name).read_text(encoding="utf-8")
        assert "No issue has been published yet." in html
        assert "since ;" not in html and "since  " not in html and "last 0 days" not in html


def test_with_an_issue_the_review_is_written_as_before(repo):
    _publish()
    result = CliRunner().invoke(app, ["site"])
    assert result.exit_code == 0, result.output
    assert "[OK] review" in result.output and "SKIPPED" not in result.output
    assert (paths.DOCS / "design-review.html").exists()
    assert "1 issues since August 2026" in (paths.ROOT / "site" / "index.html").read_text(encoding="utf-8")


def test_a_review_that_fails_on_a_real_archive_still_exits_1(repo, monkeypatch):
    _publish()

    def broken():
        raise IndexError("list index out of range")

    monkeypatch.setattr(site, "build_design_review", broken)
    assert CliRunner().invoke(app, ["site"]).exit_code == 1


def test_an_archive_nobody_can_read_is_not_an_empty_one(repo):
    """`load_issues` passes over a file it cannot read, so counting what it
    returns would call a corrupt archive empty and exit 0."""
    paths.ISSUES.mkdir(parents=True, exist_ok=True)
    (paths.ISSUES / "2026-08-11.json").write_text("{", encoding="utf-8")
    with pytest.raises(RuntimeError, match="none of them can be read"):
        site.archive_is_empty()
    assert CliRunner().invoke(app, ["site"]).exit_code == 1


def test_only_main_is_deployed():
    text = (Path(__file__).resolve().parents[1] / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    jobs = yaml.safe_load(text)["jobs"]
    assert jobs["deploy"]["if"] == "github.ref == 'refs/heads/main'"
    assert any(step.get("run") == "uv run uc site" for step in jobs["build"]["steps"])
