# SPDX-License-Identifier: MIT
"""Build the website from ``site/`` into one folder. Offline, standard library only.

    python -B scripts/build_site.py --out _site

The address of the website stands in one place, ``site/site.json``. Every page gets the frame
``site/frame.html``. A page in ``site/pages/`` starts with a comment that holds its title, its
description, its date and its schema.org data as JSON. It can also name files of this repository
that are copied beside it (``copies``), and what Google Scholar reads about an article (``citation``).
"""
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def pages():
    """{path on the website: (what the page says about itself, its text)}. The front page has the path ""."""
    out = {}
    for file in sorted((SITE / "pages").glob("*.html")):
        head, _, text = file.read_text(encoding="utf-8").partition("-->")
        if not head.startswith("<!--") or not text:
            raise SystemExit(f"{file.name} does not start with its title and description")
        out["" if file.stem == "index" else file.stem + "/"] = (json.loads(head[len("<!--"):]), text.strip())
    return out


def fill(text, values):
    """Replace each {{name}}. An unknown name stops the build."""
    return re.sub(r"\{\{(\w+)\}\}", lambda found: values[found[1]], text)


def build(out):
    """Write the finished website into an empty or new folder. Return the paths of its pages."""
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out.name} is not empty")
    settings, frame = json.loads((SITE / "site.json").read_text(encoding="utf-8")), (SITE / "frame.html").read_text(encoding="utf-8")
    shutil.copytree(SITE / "files", out, dirs_exist_ok=True)
    found = pages()
    for page, (about, text) in found.items():
        values = {**settings, "page": page, "root": "../" if page else "./", "updated": about["updated"],
                  "title": escape(about["title"]), "description": escape(about["description"])}
        data = {"@context": "https://schema.org", "@graph": about["schema"]}
        values["schema"] = fill(json.dumps(data, ensure_ascii=False), {**settings, "page": page}).replace("<", "\\u003c")
        values["content"] = fill(text, values)
        values["citation"] = "".join(f'<meta name="{name}" content="{escape(fill(value, values))}">\n'
                                     for name, value in about.get("citation", {}).items())
        (out / page).mkdir(exist_ok=True)
        for name, source in about.get("copies", {}).items():
            shutil.copyfile(ROOT / source, out / page / name)
        (out / page / "index.html").write_text(fill(frame, values), encoding="utf-8", newline="\n")
    address = settings["address"]
    entries = "".join(f"<url><loc>{escape(address + page)}</loc><lastmod>{about['updated']}</lastmod></url>\n"
                      for page, (about, _) in found.items())
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/'
                                     f'sitemap/0.9">\n{entries}</urlset>\n', encoding="utf-8", newline="\n")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {address}sitemap.xml\n", encoding="utf-8", newline="\n")
    return list(found)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the website from site/ into one folder.")
    parser.add_argument("--out", default="_site", help="A new or empty folder (default: _site)")
    made = build(parser.parse_args().out)
    print(f"Built {len(made)} pages.")
