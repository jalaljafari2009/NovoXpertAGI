# SPDX-License-Identifier: MIT
"""The website in ``site/``: its links, what search engines read, and that it loads nothing from elsewhere.

The website is built into a temporary folder. Nothing is requested from the network. Links into
this repository are checked against the files here.
"""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402

VOID = {"meta", "link", "img", "br", "hr", "input", "rect", "path", "circle", "line"}
# Other places that a page may link to. A new one is a decision, so it is added here by hand.
ELSEWHERE = ("https://github.com/jalaljafari2009/ERGT", "https://creativecommons.org/licenses/by/4.0/")
PROMISES = r"first agi|better than chatgpt|\bproven\b|\bproves\b|revolutionary|breakthrough"
KINSHIP = r"\b(brother|sister|daughter|son|niece|nephew|aunt|uncle|cousin|mother|father|grand\w+)s?\b"


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags, self.open, self.ids, self.words, self.data, self.title = [], [], [], [], "", ""
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs, tuple(self.open)))
        self.ids += [attrs["id"]] if "id" in attrs else []
        if tag not in VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs), tuple(self.open)))

    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            raise AssertionError(f"</{tag}> closes nothing")

    def handle_data(self, text):
        if "script" in self.open:
            self.data += text
        elif "title" in self.open:
            self.title += text
        elif "main" in self.open and "svg" not in self.open:
            self.words += text.split()

    def all(self, tag):
        return [attrs for name, attrs, _ in self.tags if name == tag]

    def meta(self, name):
        found = [a["content"] for a in self.all("meta") if name in (a.get("name"), a.get("property"))]
        return found[0] if len(found) == 1 else found


def anchors(markdown):
    """The addresses that GitHub gives to the headings of a file."""
    plain = [re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", h) for h in re.findall(r"^#+ (.+)$", markdown, re.M)]
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in plain}


class Website(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name) / "site"
        cls.paths = build_site.build(cls.out)
        cls.settings = json.loads((build_site.SITE / "site.json").read_text(encoding="utf-8"))
        cls.address, cls.repository = cls.settings["address"], cls.settings["repository"]
        cls.raw = {p: (cls.out / p / "index.html").read_text(encoding="utf-8") for p in cls.paths}
        cls.pages = {p: Page(text) for p, text in cls.raw.items()}

    def test_the_address_stands_in_one_place(self):
        host = urlsplit(self.address).netloc
        found = [f.name for f in build_site.SITE.rglob("*") if f.is_file() and host.encode() in f.read_bytes()]
        self.assertEqual([f for f in found if f != "README.md"], ["site.json"])
        self.assertTrue(self.address.startswith("https://") and self.address.endswith("/"))

    def test_every_page_says_what_it_is(self):
        for path, page in self.pages.items():
            self.assertEqual(page.all("html")[0]["lang"], "en")
            self.assertTrue(30 <= len(page.title) <= 65, page.title)
            self.assertTrue(110 <= len(page.meta("description")) <= 165, len(page.meta("description")))
            self.assertEqual([a["href"] for a in page.all("link") if a["rel"] == "canonical"], [self.address + path])
            self.assertEqual((page.meta("og:url"), page.meta("og:title")), (self.address + path, page.title))
            self.assertIn("width=device-width", page.meta("viewport"))
        for name in ("title", "description"):
            self.assertEqual(len({build_site.pages()[p][0][name] for p in self.paths}), len(self.paths))

    def test_one_main_heading_and_no_level_left_out(self):
        for _, page in self.pages.items():
            levels = [int(tag[1]) for tag, *_ in page.tags if re.fullmatch("h[1-6]", tag)]
            self.assertEqual((levels[0], levels.count(1)), (1, 1))
            self.assertTrue(all(b <= a + 1 for a, b in zip(levels, levels[1:])), levels)
            self.assertEqual((len(page.all("main")), page.open), (1, []))
            self.assertEqual(len(page.ids), len(set(page.ids)))

    def test_nothing_is_loaded_from_elsewhere_and_no_script_runs(self):
        for path, page in self.pages.items():
            self.assertEqual([a.get("type") for a in page.all("script")], ["application/ld+json"])
            self.assertIn("script-src 'none'", self.raw[path])
            loaded = [a["src"] for _, a, _ in page.tags if "src" in a] + [
                a["href"] for a in page.all("link") if a["rel"] != "canonical"]
            for target in loaded:
                self.assertNotRegex(target, r"^(\w+:|//)")
                self.assertTrue((self.out / path / target).resolve().is_file(), target)
            self.assertFalse([a for _, a, _ in page.tags if "style" in a or any(k.startswith("on") for k in a)])
            self.assertFalse({"iframe", "form", "object", "embed"} & {tag for tag, *_ in page.tags})
        for file in self.out.iterdir():
            if file.suffix in (".css", ".svg"):
                text = file.read_text(encoding="utf-8").replace('xmlns="http://www.w3.org/2000/svg"', "")
                self.assertNotRegex(text, r"https?:|@import|url\(|<script")

    def test_every_link_leads_somewhere(self):
        for path, page in self.pages.items():
            for link in page.all("a"):
                self.link(path, link["href"])

    def link(self, path, href):
        target, _, anchor = urljoin(self.address + path, href).partition("#")
        if target.startswith(self.address):
            place = target[len(self.address):]
            self.assertTrue(place in self.paths or (self.out / place).is_file(), href)
            self.assertTrue(not anchor or anchor in self.pages[place].ids, href)
        elif target.startswith(self.repository):
            place = target[len(self.repository):]
            if place.startswith("blob/main/"):
                file = ROOT / unquote(place[len("blob/main/"):])
                self.assertTrue(file.is_file(), href)
                self.assertTrue(not anchor or anchor in anchors(file.read_text(encoding="utf-8")), href)
            else:
                self.assertRegex(place, r"^$|^discussions$|^(issues|pull)/\d+$|^issues/new/choose$")
        else:
            self.assertTrue(target.startswith(ELSEWHERE), href)

    def test_the_front_page_leads_to_every_page(self):
        found = {urljoin(self.address, a["href"])[len(self.address):] for a in self.pages[""].all("a")}
        self.assertEqual(set(self.paths) - found, set())
        self.assertNotIn("In preparation", self.raw[""])

    def test_the_article_can_be_found_by_google_scholar(self):
        """It asks for the title, the author, the date and the PDF in the same folder as the page with the abstract."""
        page, pdf = self.pages["article/"], "distributed-collective-intelligence.pdf"
        source = (ROOT / "research/papers" / pdf).read_bytes()
        self.assertEqual((self.out / "article" / pdf).read_bytes(), source)
        self.assertLess(len(source), 5_000_000)
        self.assertEqual(page.meta("citation_pdf_url"), f"{self.address}article/{pdf}")
        self.assertEqual((page.meta("citation_author"), page.meta("citation_publication_date")), ("Jafari, Jalal", "2026/12/28"))
        written = " ".join((ROOT / "CITATION.cff").read_text(encoding="utf-8").split())
        self.assertIn(page.meta("citation_title"), written)
        self.assertIn("not peer reviewed", " ".join(page.words))

    def test_the_licence_of_the_article_is_the_one_in_the_citation_file(self):
        self.assertIn("license: CC-BY-4.0", (ROOT / "CITATION.cff").read_text(encoding="utf-8"))
        for path in self.pages:
            for link in re.findall(r"https?://creativecommons\.org/[^\"<\s]*", self.raw[path]):
                self.assertEqual(link, "https://creativecommons.org/licenses/by/4.0/", path)
        self.assertIn("creativecommons.org", self.raw["article/"])

    def test_every_result_names_its_record(self):
        for path, _ in self.pages.items():
            for block in re.findall(r'<li><strong class="big">.*?</li>', self.raw[path], re.S):
                self.assertRegex(block, r'<a href="https://github\.com/[^"]+">Record: ')

    def test_pictures_have_a_text_and_a_size(self):
        for _, page in self.pages.items():
            for a in page.all("img"):
                self.assertTrue({"alt", "width", "height"} <= set(a), a)
            for a in page.all("svg"):
                self.assertEqual(a.get("role"), "img")
                self.assertGreater(len(a["aria-label"]), 40)
            self.assertEqual(page.meta("og:image"), self.address + "preview.png")
        size = struct.unpack(">II", (self.out / "preview.png").read_bytes()[16:24])
        self.assertEqual(size, (1200, 630))

    def test_data_for_search_engines(self):
        for path, page in self.pages.items():
            data = json.loads(page.data)
            self.assertEqual(data["@context"], "https://schema.org")
            kinds = [thing["@type"] for thing in data["@graph"]]
            self.assertTrue({"SoftwareSourceCode", "ScholarlyArticle"} <= set(kinds) if not path else "BreadcrumbList" in kinds)
            for url in re.findall(r'"(https?://[^"]+)"', page.data):
                if url.startswith((self.address, self.repository)) and not url.endswith("preview.png"):
                    self.link(path, re.sub("#(website|software|article)$", "", url))
        found = [e.text for e in ElementTree.parse(self.out / "sitemap.xml").iter() if e.tag.endswith("}loc")]
        self.assertEqual(found, [self.address + p for p in self.paths])
        self.assertIn(f"Sitemap: {self.address}sitemap.xml", (self.out / "robots.txt").read_text(encoding="utf-8"))

    def test_the_text_keeps_our_rules(self):
        """No promises, no worked family examples, and a question is answered in 400 to 800 words."""
        for path, page in self.pages.items():
            text = " ".join(page.words)
            self.assertIsNone(re.search(PROMISES, text, re.I))
            self.assertIsNone(re.search(KINSHIP, text, re.I))
            if path:
                self.assertTrue(400 <= len(page.words) <= 800, len(page.words))
        front = " ".join(self.pages[""].words[:130])
        for words in ("open research project", "early prototype", "Join"):
            self.assertIn(words, front)

    def test_the_build_does_not_overwrite_a_folder(self):
        with self.assertRaises(SystemExit):
            build_site.build(self.out)


if __name__ == "__main__":
    unittest.main()
