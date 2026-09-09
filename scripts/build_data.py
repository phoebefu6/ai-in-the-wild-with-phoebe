#!/usr/bin/env python3
"""Single reader for the Mon - AI in the Wild archive.

Parses the two source-of-truth markdown files in the li-mon-pick project folder
and emits one posts.json used by every page and every mockup.

    posts-and-comments.md  ->  caption, first comment, second comment, meta, source
    content-database.md    ->  industry, key metric, format, research path

Never edit posts.json by hand. Re-run this script instead.
"""

from __future__ import annotations

import json
import re
from datetime import date
from dataclasses import dataclass, field, asdict
from pathlib import Path

SOURCE_DIR = Path("/Users/phoebe.fu/Documents/Claude_Work/li-mon-pick")
POSTS_MD = SOURCE_DIR / "posts-and-comments.md"
DB_MD = SOURCE_DIR / "content-database.md"
OUT = Path(__file__).resolve().parent.parent / "assets" / "posts.json"

HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2}) · (.+?)\s*\((.+)\)\s*$")
BLOCK_HEADING = re.compile(r"^### (.+?)\s*$")
URL = re.compile(r"https?://[^\s)\]]+")


@dataclass
class Post:
    date: str
    title: str
    status: str
    company: str = ""
    industry: str = ""
    metric: str = ""
    fmt: str = ""
    visual: str = ""
    source: str = ""
    source_note: str = ""
    caption: str = ""
    comment: str = ""
    comment2: str = ""
    caption_chars: int = 0
    comment_chars: int = 0
    hashtags: list[str] = field(default_factory=list)
    research: str = ""


def split_entries(text: str) -> list[tuple[re.Match, str]]:
    lines = text.splitlines()
    starts = [(i, m) for i, line in enumerate(lines) if (m := HEADING.match(line))]
    out = []
    for idx, (line_no, match) in enumerate(starts):
        end = starts[idx + 1][0] if idx + 1 < len(starts) else len(lines)
        out.append((match, "\n".join(lines[line_no + 1 : end])))
    return out


def fenced_blocks(body: str) -> list[tuple[str, str]]:
    """Every fenced code block with the label line that introduced it.

    Entry style drifted over the series: newer posts use '### Caption' headings,
    older ones use a bold '**Self-first comment**' line or no label at all. The
    label is whatever non-empty line sat closest above the fence.
    """
    blocks: list[tuple[str, str]] = []
    label = ""
    last_line = ""
    buffer: list[str] = []
    in_fence = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_fence:
                in_fence = False
                blocks.append((label, "\n".join(buffer).strip("\n")))
                buffer = []
            else:
                in_fence = True
                label = last_line
            continue
        if in_fence:
            buffer.append(line)
        elif stripped:
            last_line = stripped
    return blocks


def classify(blocks: list[tuple[str, str]], post: "Post") -> None:
    unlabelled: list[str] = []
    for label, text in blocks:
        low = label.lower()
        if "second comment" in low or ("course" in low and "comment" in low):
            post.comment2 = post.comment2 or text
        elif "first comment" in low or "first-comment" in low:
            post.comment = post.comment or text
        elif "caption" in low or low.startswith("### post") or low == "### post":
            post.caption = post.caption or text
        else:
            unlabelled.append(text)

    for text in unlabelled:
        if not post.caption:
            post.caption = text
        elif not post.comment:
            post.comment = text
        elif not post.comment2:
            post.comment2 = text


def parse_posts() -> list[Post]:
    posts: list[Post] = []
    for match, body in split_entries(POSTS_MD.read_text(encoding="utf-8")):
        date, title, status = match.groups()
        post = Post(date=date, title=title.strip(), status=status.strip())

        meta_head = body.split("```", 1)[0]

        visual = re.search(r"(?:Visual|Image):\*{0,2}\s*`([^`]+)`", meta_head)
        if visual:
            post.visual = Path(visual.group(1)).name

        fmt = re.search(r"(?:^|\*\*)Format:\*{0,2}\s*(.+?)\s*(?:·|\||$)", meta_head, re.M)
        if fmt:
            post.fmt = fmt.group(1).strip()

        source_line = re.search(r"(?:^|\s)Source:\*{0,2}\s*(.+)$", meta_head, re.M)
        if source_line:
            raw = source_line.group(1).strip()
            post.source_note = raw

        classify(fenced_blocks(body), post)

        if not post.source:
            # the first comment always carries the primary source as a bare URL
            urls = URL.findall(post.comment)
            if urls:
                post.source = urls[0].rstrip(".,)")
        if not post.source and post.source_note:
            found = URL.search(post.source_note)
            if found:
                post.source = found.group(0).rstrip(".,)")

        post.caption_chars = len(post.caption)
        post.comment_chars = len(post.comment)
        post.hashtags = re.findall(r"#\w+", post.caption)
        posts.append(post)
    return posts


def parse_database() -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    for line in DB_MD.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| 20"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 8:
            continue
        date, company, industry, metric, fmt, status, assets, source = cells[:8]
        research = re.search(r"\(research/([^)]+)\)", assets)
        rows[f"{date}|{company}"] = {
            "date": date,
            "company": company,
            "industry": industry,
            "metric": metric,
            "fmt": fmt,
            "status": status,
            "research": research.group(1) if research else "",
            "source": source,
        }
    return rows


def merge(posts: list[Post], rows: dict[str, dict[str, str]]) -> list[Post]:
    by_date: dict[str, list[dict[str, str]]] = {}
    for row in rows.values():
        by_date.setdefault(row["date"], []).append(row)

    for post in posts:
        candidates = by_date.get(post.date, [])
        row = candidates[0] if candidates else None
        if len(candidates) > 1:
            # pick the row whose company name shares the most words with the title
            title_words = set(re.findall(r"\w+", post.title.lower()))
            row = max(
                candidates,
                key=lambda r: len(title_words & set(re.findall(r"\w+", r["company"].lower()))),
            )
        if row:
            post.company = row["company"]
            post.industry = row["industry"]
            post.metric = row["metric"]
            post.research = row["research"]
            if not post.fmt:
                post.fmt = row["fmt"]
            if not post.source:
                found = URL.search(row["source"])
                if found:
                    post.source = found.group(0).rstrip(".,)")
    return posts


def main() -> None:
    today = date.today().isoformat()
    posts = merge(parse_posts(), parse_database())

    # Publish window: an entry belongs on the public archive once its slot date
    # has arrived. Drafts for a future Monday stay off the site, and superseded
    # drafts ("Not posted") never go up at all.
    posts = [
        p for p in posts
        if not p.status.lower().startswith("not posted") and p.date <= today
    ]
    posts.sort(key=lambda p: p.date, reverse=True)
    payload = {
        "series": "Mon - AI in the Wild",
        "author": "Phoebe Fu",
        "linkedin": "https://www.linkedin.com/in/phoebe-fu-50168895/",
        "count": len(posts),
        "posts": [asdict(p) for p in posts],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, indent=2, ensure_ascii=False)
    OUT.write_text(body, encoding="utf-8")
    # A JS twin of the same payload: pages load it with a plain <script> tag, so
    # the archive works from file:// as well as from GitHub Pages (fetch() of a
    # local .json is blocked by CORS when opened as a file).
    OUT.with_name("posts-data.js").write_text(
        "// Generated by scripts/build_data.py - do not edit by hand.\n"
        f"window.ARCHIVE = {body};\n",
        encoding="utf-8",
    )

    missing = [p.date for p in posts if not p.caption or not p.comment]
    print(f"wrote {OUT} - {len(posts)} posts")
    print(f"industries: {len({p.industry for p in posts if p.industry})}")
    if missing:
        print(f"WARNING incomplete entries: {missing}")


if __name__ == "__main__":
    main()
