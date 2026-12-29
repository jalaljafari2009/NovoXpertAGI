# The website

[Project](../README.md) · [What we learned](../research/FINDINGS.md) · [Build script](../scripts/build_site.py) · [Test](../tests/unit/test_site.py)

Plain HTML and one style sheet for GitHub Pages. No scripts, no cookies, nothing from other servers. **It is not online yet.** The project owner switches Pages on.

```sh
python -B scripts/build_site.py --out _site
python -B -m http.server --bind 127.0.0.1 --directory _site
python -B -m unittest discover -s tests/unit -p test_site.py
```

The first line builds the website into a new folder, the second shows it at `http://127.0.0.1:8000/`, and the third tests it without a network.

| File | What it is |
|---|---|
| [site.json](site.json) | **The address of the website.** To move to another domain, change this one line |
| [frame.html](frame.html) | The head, the menu and the foot of every page |
| [pages/](pages/) | One file for each page. `index.html` is the front page, and `take-back-a-lesson.html` becomes `/take-back-a-lesson/`. `article.html` holds the abstract and what Google Scholar reads, and the build copies the PDF beside it |
| [files/](files/) | The style sheet and the pictures. They are copied as they are |
| [preview.svg](preview.svg) | The source of `files/preview.png`, which other websites show beside a link. Export it again at 1200 x 630 after a change |
| [website.yml](website.yml) | The workflow that publishes the website. **It does nothing as long as it is in this folder** |

## Publish it

1. Move `website.yml` to `.github/workflows/`. A person whose access to GitHub includes workflows has to do that.
2. Switch Pages on: Settings, Pages, Source: GitHub Actions.
3. Start the workflow `website` by hand, on `main`. It runs the test, builds the website and publishes that folder only. Every later change needs the same start by hand.

## Add a page

1. Copy a page in `pages/`. The comment on top holds its title (30 to 65 characters), its description (110 to 165), its date and its data for search engines.
2. Write `{{root}}` before a link inside the website, `{{repository}}` before a link to this repository and `{{address}}` only in the data.
3. Link the page from the front page and run the test. The sitemap follows by itself.
4. Two entries are optional: `copies` names files of this repository that are copied beside the page, and `citation` holds the data of an article for Google Scholar.

**How we write:** the answer in the first two sentences, then an example with invented data, what we measured, and what we do not know, in 400 to 800 simple words. Every number links to its record. Use only claims from the [README](../README.md) and from [what we learned](../research/FINDINGS.md), with their limits. No promises, and no worked family examples: one volunteer builds an independent checker and must not see them. The test refuses words of kinship and the usual promises.
