# SPDX-License-Identifier: MIT
"""Build the design PDF from Markdown with an installed Chrome or Edge, offline.

    python -B scripts/docs/build_design_pdf.py

Reads docs/DESIGN_3.md and writes docs/NovoXpertAGI-design-3.pdf. Standard library
only. The browser runs headless with a temporary profile, and all network access is
blocked three ways: a content policy in the page, a dead proxy and a resolver rule.
Local images are embedded. Links to repository files become links to the public
repository, so no path from this machine reaches the PDF.

It covers the Markdown used by the design page: headings, paragraphs, nested lists,
tables, block quotes, code, links, images and simple flowcharts. Mermaid cannot be
drawn offline, so a flowchart becomes a readable list of its connections. Any other
Mermaid diagram becomes a short pointer to the online page.
"""
from __future__ import annotations

import argparse
import base64
from html import escape, unescape
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote
import zlib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/DESIGN_3.md"
OUTPUT = ROOT / "docs/NovoXpertAGI-design-3.pdf"
REPOSITORY = "https://github.com/jalaljafari2009/NovoXpertAGI/blob/main/"
PLACEHOLDER = "Placeholder, replaced before review."
IMAGE_TYPES = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg"}

CSS = """
@page { size: A4; margin: 21mm 17mm 19mm;
  @top-left { content: "NovoXpertAGI"; font: 700 10pt 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    color: #12304A; border-bottom: .6pt solid #CBD6DE; margin-bottom: 5mm; }
  @top-right { content: "DESIGN 3.0"; font: 600 7.5pt 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    color: #0F766E; letter-spacing: .8pt; border-bottom: .6pt solid #CBD6DE; margin-bottom: 5mm; }
  @bottom-left { content: "Open research project. Proposals are labelled as proposals.";
    font: 7.5pt 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #5B6B7B; }
  @bottom-right { content: counter(page) " / " counter(pages);
    font: 600 8pt 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #0F766E; }
}
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; color: #1F3342; font: 10pt/1.5 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  overflow-wrap: break-word; }
h1, h2, h3, h4, h5, h6 { color: #12304A; line-height: 1.22; break-after: avoid; break-inside: avoid; }
h1 { font-size: 23pt; margin: 0 0 4mm; }
h2 { font-size: 16pt; margin: 9mm 0 3mm; padding-top: 3mm; border-top: 1.6pt solid #0F766E; }
h3 { font-size: 12pt; margin: 6mm 0 2mm; color: #0F766E; }
h4, h5, h6 { font-size: 10.5pt; margin: 5mm 0 1.5mm; }
p { margin: 0 0 3mm; orphans: 2; widows: 2; }
h2 + p, h3 + p, h4 + p { break-inside: avoid; }
p.nav { font-size: 8.5pt; color: #5B6B7B; }
p.lead { break-after: avoid; }
a { color: #0F766E; text-decoration: none; }
ul, ol { margin: 0 0 3mm; padding-left: 6mm; }
li { margin: 0 0 1.4mm; orphans: 2; widows: 2; }
li > ul, li > ol { margin: 1.2mm 0 0; }
li::marker { color: #0F766E; font-weight: 600; }
blockquote { margin: 4mm 0; padding: 3mm 4.5mm; background: #EAF5F2; border-left: 2.4pt solid #0F766E;
  border-radius: 0 2mm 2mm 0; break-inside: avoid; }
blockquote > :last-child { margin-bottom: 0; }
table { width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-size: 8.8pt; line-height: 1.42; }
table.whole { break-inside: avoid; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
tbody tr:first-child, tbody tr:nth-last-child(2), tbody tr:nth-last-child(3) { break-after: avoid; }
th { background: #12304A; color: #FFFFFF; text-align: left; font-weight: 600; }
th, td { padding: 1.8mm 2.6mm; vertical-align: top; }
td { border-bottom: .5pt solid #CBD6DE; }
tbody tr:nth-child(odd) td { background: #F4F8F8; }
td:first-child { font-weight: 600; color: #0B5F58; }
code { font: .9em Consolas, Menlo, 'DejaVu Sans Mono', monospace; background: #EEF2F5; padding: 0 .8mm;
  border-radius: 1mm; }
pre { margin: 3mm 0 4mm; padding: 3mm 4mm; background: #F2F5F8; border: .5pt solid #D6DEE6;
  border-radius: 2mm; white-space: pre-wrap; font-size: 8.6pt; line-height: 1.42; }
pre.whole { break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; }
img { max-width: 100%; }
figure { margin: 4mm 0; text-align: center; break-inside: avoid; }
figure img { max-height: 155mm; }
hr { border: 0; border-top: .6pt solid #CBD6DE; margin: 6mm 0; }
.diagram { margin: 4mm 0; padding: 3mm 4.5mm; background: #F2F5F8; border: .5pt solid #D6DEE6;
  border-radius: 2mm; break-inside: avoid; }
.diagram p { font-weight: 600; color: #12304A; margin-bottom: 1.5mm; }
.diagram ul { margin: 0; }
"""


class BuildError(Exception):
    """A problem the person running the build can fix."""


# --- Mermaid ---------------------------------------------------------------

NODE = re.compile(r"""\s*([A-Za-z0-9_]+)\s*
    (?:(\[\[|\[\(|\(\[|\(\(|\[|\(|\{\{|\{|>)\s*("[^"]*"|[^\]\)\}]*?)\s*(?:\]\]|\)\]|\]\)|\)\)|\}\}|\]|\)|\}))?
    (?::::[A-Za-z0-9_]+)?\s*""", re.X)
EDGE = re.compile(r"\s*(?:--\s*(?P<a>[^->|][^|>]*?)\s*-->|-\.\s*(?P<b>[^->|][^|>]*?)\s*\.->"
                  r"|(?:-->|---|-\.->|-\.-|==>|<-->)(?:\s*\|(?P<c>[^|]*)\|)?)")


def flowchart_edges(source):
    """Return [(from, label, to)] for a simple flowchart, or None when unsure."""
    lines = [line.strip().rstrip(";") for line in source.splitlines()]
    lines = [line for line in lines if line and not line.startswith("%%")]
    if not lines or not re.match(r"(flowchart|graph)\b", lines[0]):
        return None
    names, edges = {}, []

    def group(text, at):
        members = []
        while True:
            m = NODE.match(text, at)
            if not m:
                return None, at
            if m[3] is not None:
                label = re.sub(r"<br\s*/?>", " ", m[3].strip('"'))
                names[m[1]] = unescape(re.sub(r"<[^>]+>|[*`]", "", label)).strip()
            members.append(m[1])
            at = m.end()
            if at < len(text) and text[at] == "&":
                at += 1
                continue
            return members, at

    for line in lines[1:]:
        if re.match(r"(subgraph|end|direction|classDef|class|style|linkStyle|click|acc\w+)\b", line):
            continue
        left, at = group(line, 0)
        if left is None:
            return None
        while at < len(line):
            m = EDGE.match(line, at)
            if not m:
                return None
            right, at = group(line, m.end())
            if right is None:
                return None
            label = (m["a"] or m["b"] or m["c"] or "").strip().strip('"')
            edges.extend((a, label, b) for a in left for b in right)
            left = right
    return [(names.get(a, a), label, names.get(b, b)) for a, label, b in edges] or None


def mermaid(source):
    edges = flowchart_edges(source)
    if edges is None:
        return ('<div class="diagram"><p>Diagram</p>This diagram is drawn on the online '
                "version of this page.</div>")
    grouped = {}
    for a, label, b in edges:
        target = f"{escape(b)} ({escape(label)})" if label else escape(b)
        grouped.setdefault(a, []).append(target)
    rows = "".join(f"<li><strong>{escape(a)}</strong> &rarr; {'; '.join(to)}</li>"
                   for a, to in grouped.items())
    return f'<div class="diagram"><p>Diagram, read as connections</p><ul>{rows}</ul></div>'


# --- Markdown --------------------------------------------------------------

BULLET = re.compile(r"( *)([-*+]|\d{1,9}[.)])( +)(.*)")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})\s*([^`]*)$")
HEADING = re.compile(r" {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
RULE = re.compile(r" {0,3}([-*_])(?:\s*\1){2,}\s*$")
DIVIDER = re.compile(r"\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)


class Converter:
    def __init__(self, source, root=ROOT, repository=REPOSITORY):
        self.source, self.root, self.repository = Path(source).resolve(), Path(root), repository
        self.slugs, self.warnings, self.title = {}, [], None

    def convert(self, text):
        text = re.sub(r"<!--.*?-->", "", text.replace("\r\n", "\n"), flags=re.S)
        return self.blocks(text.expandtabs(4).split("\n"))

    def local(self, target):
        """Resolve a relative target. None means it lies outside the repository."""
        path = (self.source.parent / unquote(target.split("#", 1)[0])).resolve()
        return path if path.is_relative_to(self.root) else None

    def href(self, target):
        target = unescape(target)
        if re.match(r"(https?://|mailto:|#)", target):
            return target
        if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target):
            raise BuildError(f"Unsupported link scheme: {target}")
        path = self.local(target)
        if path is None:
            self.warnings.append(f"link outside the repository kept as plain text: {target}")
            return None
        if not path.exists():
            raise BuildError(f"Missing link target: {target}")
        fragment = "#" + target.split("#", 1)[1] if "#" in target else ""
        return self.repository + path.relative_to(self.root).as_posix() + fragment

    def image(self, target, alt):
        target = unescape(target)
        if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:|//", target):
            raise BuildError(f"Only local images can be embedded: {target}")
        path = self.local(target)
        kind = IMAGE_TYPES.get(path.suffix.lower()) if path else None
        if kind is None or not path.is_file():
            raise BuildError(f"Missing or unsupported image: {target}")
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'<img src="data:{kind};base64,{data}" alt="{escape(unescape(alt))}">'

    def image_tag(self, tag):
        found = dict(re.findall(r'([\w-]+)\s*=\s*"([^"]*)"', tag))
        return self.image(found.get("src", ""), found.get("alt", ""))

    def inline(self, text):
        kept = []

        def keep(html):
            kept.append(html)
            return f"\x00{len(kept) - 1}\x00"

        def link(m):
            href = self.href(m[2])
            return m[1] if href is None else (
                keep(f'<a href="{escape(href)}">') + m[1] + keep("</a>"))

        text = text.replace("\x00", "")
        text = re.sub(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)",
                      lambda m: keep(f"<code>{escape(m[2].strip())}</code>"), text, flags=re.S)
        text = re.sub(r"\\([!-/:-@\[-`{-~])", lambda m: keep(escape(m[1])), text)
        text = IMG_TAG.sub(lambda m: keep(self.image_tag(m[0])), text)
        text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                      lambda m: keep(self.image(m[2], m[1])), text)
        text = re.sub(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", link, text)
        text = re.sub(r"<(https?://[^>\s]+)>",
                      lambda m: keep(f'<a href="{escape(m[1])}">{escape(m[1])}</a>'), text)
        text = re.sub(r"</?(?:sub|sup|kbd|em|strong)>|<br\s*/?>", lambda m: keep(m[0]), text)
        text = re.sub(r"</?(?:p|div|a|details|summary|picture|source|span)\b[^>]*>", "", text)
        text = re.sub(r"(?: {2,}|\\)\n", lambda m: keep("<br>"), text)
        text = escape(unescape(text), quote=False)
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"\*(?=\S)(.+?)(?<=\S)\*", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"~~(.+?)~~", r"<s>\1</s>", text, flags=re.S)
        while "\x00" in text:
            text = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], text)
        return text

    def heading(self, level, text):
        html = self.inline(text)
        plain = unescape(re.sub(r"<[^>]+>", "", html))
        if level == 1 and self.title is None:
            self.title = plain
        slug = re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")
        n = self.slugs[slug] = self.slugs.get(slug, -1) + 1
        return f'<h{level} id="{escape(slug)}{f"-{n}" if n else ""}">{html}</h{level}>'

    @staticmethod
    def cells(line):
        line = re.sub(r"`[^`]*`", lambda m: m[0].replace(r"\|", "\x01").replace("|", "\x01"), line.strip())
        line = line.replace(r"\|", "\x01").removeprefix("|").removesuffix("|")
        return [cell.strip().replace("\x01", "|") for cell in line.split("|")]

    def table(self, lines):
        head, rows = self.cells(lines[0]), [self.cells(line) for line in lines[2:]]
        align = [("center" if c.startswith(":") else "right") if c.endswith(":") else ""
                 for c in self.cells(lines[1])]
        # A table that fits on part of a page stays whole. A long one repeats its header.
        size = sum(max(60 * len(row), len(" ".join(row))) for row in rows)
        out = [f'<table{" class=whole" if size < 2200 else ""}><thead>']

        def row(cells, tag):
            cells = (cells + [""] * len(head))[:len(head)]
            style = (align + [""] * len(head))[:len(head)]
            return "<tr>" + "".join(
                f'<{tag}{f" style=text-align:{a}" if a else ""}>{self.inline(c)}</{tag}>'
                for c, a in zip(cells, style)) + "</tr>"

        out += [row(head, "th"), "</thead><tbody>", *(row(r, "td") for r in rows), "</tbody></table>"]
        return "".join(out)

    def paragraph(self, lines, after_title):
        html = self.inline("\n".join(line.lstrip() for line in lines).rstrip())
        text = re.sub(r"<[^>]+>", "", html).strip()
        if "<img" in html and not text:
            return f"<figure>{html}</figure>"
        if not text:
            return ""
        rest = re.sub(r"\[[^\]]*\]\([^)]*\)|[\s·|]", "", "".join(lines))
        kind = " class=nav" if after_title and not rest else (
            " class=lead" if text.endswith(":") else "")
        return f"<p{kind}>{html}</p>"

    def starts_block(self, lines, i):
        line = lines[i]
        return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line)
                    or line.lstrip().startswith(">") or BULLET.match(line) or self.is_table(lines, i))

    @staticmethod
    def is_table(lines, i):
        return ("|" in lines[i] and i + 1 < len(lines) and "|" in lines[i + 1]
                and bool(DIVIDER.match(lines[i + 1])))

    def blocks(self, lines):
        out, i, after_title = [], 0, False
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            was_title, after_title = after_title, False
            if m := FENCE.match(line):
                body, i = [], i + 1
                while i < len(lines) and not re.match(
                        rf" {{0,3}}{re.escape(m[1][0])}{{{len(m[1])},}}\s*$", lines[i]):
                    body.append(lines[i])
                    i += 1
                i += 1
                code = "\n".join(body)
                if m[2].strip().lower().startswith("mermaid"):
                    out.append(mermaid(code))
                else:
                    whole = " class=whole" if len(body) <= 40 else ""
                    out.append(f"<pre{whole}><code>{escape(code)}</code></pre>")
            elif m := HEADING.match(line):
                out.append(self.heading(len(m[1]), m[2]))
                after_title = len(m[1]) == 1
                i += 1
            elif RULE.match(line):
                out.append("<hr>")
                i += 1
            elif line.lstrip().startswith(">"):
                body = []
                while i < len(lines) and lines[i].strip() and (
                        lines[i].lstrip().startswith(">") or not self.starts_block(lines, i)):
                    body.append(re.sub(r"^\s*> ?", "", lines[i]))
                    i += 1
                out.append(f"<blockquote>{self.blocks(body)}</blockquote>")
            elif self.is_table(lines, i):
                start = i
                while i < len(lines) and "|" in lines[i]:
                    i += 1
                out.append(self.table(lines[start:i]))
            elif BULLET.match(line):
                html, i = self.list(lines, i)
                out.append(html)
            else:
                body = [line]
                i += 1
                while i < len(lines) and lines[i].strip() and not self.starts_block(lines, i):
                    body.append(lines[i])
                    i += 1
                out.append(self.paragraph(body, was_title))
        return "\n".join(out)

    def list(self, lines, i):
        first = BULLET.match(lines[i])
        base, ordered = len(first[1]), first[2][0].isdigit()
        items, loose = [], False
        while i < len(lines) and (m := BULLET.match(lines[i])):
            if len(m[1]) != base or m[2][0].isdigit() != ordered or RULE.match(lines[i]):
                break
            indent = base + len(m[2]) + min(len(m[3]), 4)
            body, i = [m[4]], i + 1
            while i < len(lines):
                line = lines[i]
                depth = len(line) - len(line.lstrip())
                if not line.strip():
                    after = next((x for x in lines[i:] if x.strip()), "")
                    if len(after) - len(after.lstrip()) <= base:
                        break
                    body.append("")
                elif depth > base:
                    body.append(line[min(depth, indent):])
                elif self.starts_block(lines, i) or not lines[i - 1].strip():
                    break
                else:
                    body.append(line)
                i += 1
            items.append(body)
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j > i and j < len(lines) and (n := BULLET.match(lines[j])) \
                    and len(n[1]) == base and n[2][0].isdigit() == ordered:
                loose, i = True, j
        out = []
        for body in items:
            html = self.blocks(body)
            if not loose:
                html = re.sub(r"^<p(?: class=lead)?>(.*?)</p>", r"\1", html, count=1, flags=re.S)
            box = re.match(r"(<p>)?\[([ xX])\] ", html)
            if box:
                html = (box[1] or "") + ("&#9745; " if box[2] in "xX" else "&#9744; ") + html[box.end():]
            out.append(f"<li>{html}</li>")
        tag = "ol" if ordered else "ul"
        number = int(re.match(r"\d+", first[2])[0]) if ordered else 1
        start = f" start={number}" if number != 1 else ""
        return f"<{tag}{start}>{''.join(out)}</{tag}>", i


def page(source, root=ROOT, repository=REPOSITORY):
    """Return (complete HTML, warnings) for one Markdown file."""
    text = Path(source).read_text(encoding="utf-8-sig")
    if PLACEHOLDER in text:
        raise BuildError(f"{Path(source).name} is still a placeholder. Write the text first.")
    converter = Converter(source, root, repository)
    body = converter.convert(text)
    title = escape(converter.title or "NovoXpertAGI Design 3.0")
    policy = "default-src 'none'; img-src data:; style-src 'unsafe-inline'"
    html = (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta http-equiv="Content-Security-Policy" content="{policy}">'
            f"<title>{title}</title><style>{CSS}</style></head>\n<body>\n{body}\n</body></html>\n")
    return html, converter.warnings


# --- Browser ---------------------------------------------------------------

def find_browser(explicit=None):
    """Find an installed Chrome, Edge or Chromium. Nothing is ever downloaded."""
    if explicit:
        found = shutil.which(explicit)
        if not found:
            raise BuildError(f"No browser at {explicit}")
        return found
    places = []
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(variable):
            base = Path(os.environ[variable])
            places += [base / "Google/Chrome/Application/chrome.exe",
                       base / "Microsoft/Edge/Application/msedge.exe"]
    places += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
               Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
             "microsoft-edge", "microsoft-edge-stable", "chrome", "msedge")
    for candidate in [*map(str, places), *names]:
        if found := shutil.which(candidate):
            return found
    raise BuildError("No Chrome, Edge or Chromium found. Install one yourself or pass --browser PATH. "
                     "This script never downloads a browser.")


def stop(process):
    """Stop only the browser this script started, including its child processes."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
    else:
        process.kill()
    process.wait()


def check_pdf(data):
    """Reject an incomplete file or one that carries a local file address."""
    if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
        raise BuildError("The browser did not write a complete PDF.")
    parts = [data]
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        try:
            parts.append(zlib.decompressobj().decompress(m[1]))
        except zlib.error:
            pass  # Not a compressed stream, already covered by the raw bytes.
    if any(b"file://" in part for part in parts):
        raise BuildError("The PDF contains a local file address, so it was not saved.")


def print_pdf(html, output, browser, timeout=120):
    with tempfile.TemporaryDirectory(prefix="novox-pdf-", ignore_cleanup_errors=True) as folder:
        folder = Path(folder)
        source, target = folder / "design.html", folder / "design.pdf"
        source.write_text(html, encoding="utf-8", newline="\n")
        command = [browser, "--headless", "--disable-gpu", f"--user-data-dir={folder / 'profile'}",
                   "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                   "--disable-sync", "--disable-background-networking", "--disable-component-update",
                   "--proxy-server=http://127.0.0.1:9", "--host-resolver-rules=MAP * ~NOTFOUND",
                   "--no-pdf-header-footer", "--generate-pdf-document-outline",
                   f"--print-to-pdf={target}", source.as_uri()]
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        try:
            code = process.wait(timeout)
        except subprocess.TimeoutExpired:
            raise BuildError(f"The browser did not finish within {timeout} seconds.") from None
        finally:
            if process.poll() is None:
                stop(process)
        if not target.is_file():
            raise BuildError(f"The browser wrote no PDF (exit status {code}).")
        data = target.read_bytes()
    check_pdf(data)
    output.write_bytes(data)
    return len(data)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the design PDF offline with an installed browser.")
    parser.add_argument("source", nargs="?", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--browser", help="path or command name of Chrome, Edge or Chromium")
    parser.add_argument("--html", type=Path, help="also save the intermediate HTML here")
    args = parser.parse_args(argv)
    if args.source.resolve() != SOURCE and args.output == OUTPUT:
        parser.error("pass --output when the source is not docs/DESIGN_3.md")
    try:
        html, warnings = page(args.source)
        for warning in warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        if args.html:
            args.html.write_text(html, encoding="utf-8", newline="\n")
        browser = find_browser(args.browser)
        size = print_pdf(html, args.output, browser)
    except (BuildError, OSError) as error:
        raise SystemExit(f"Not built: {error}")
    print(f"Wrote {args.output} ({size:,} bytes) with {Path(browser).name}.")


if __name__ == "__main__":
    main()
