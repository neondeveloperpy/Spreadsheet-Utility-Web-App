# TabulaFlow

A fast, browser-based toolkit for cleaning, converting, transforming, and
visualizing CSV / Excel / TSV / JSON files — built on **FastHTML + HTMX**.

This is a full rebuild of the original Spreadsheet Utility Web App, restructured
around a proper **Tool Registry** architecture with validation-first, secure
file handling throughout.

## Running it

```bash
pip install -r requirements.txt
python main.py
```

Then open `http://localhost:5001` (FastHTML's default port; use
`uvicorn main:app --reload` instead if you want auto-reload during development).

## Configuration and build steps

| Setting | Purpose |
|---|---|
| `TABULAFLOW_SITE_URL` | Public origin (e.g. `https://yourdomain.com`) used for canonical URLs, `sitemap.xml`, `robots.txt` and structured data. Set it in production. |
| `SESSION_TTL_SECONDS` | Safety-net expiry for files that are uploaded but never downloaded (default 1800). |

Files are deleted from the server **as soon as a result is downloaded**: the
original upload and every result generated from it are removed together
(`DatasetStore.discard_family`). To export another format, upload again.

**Tailwind** is compiled, not loaded from a CDN. After adding or changing
utility classes in Python files, rebuild the stylesheet:

```bash
npx tailwindcss@3.4.17 -c tailwind.config.js -i assets/tailwind.input.css -o static/css/tailwind.css --minify
```

Chart.js is served locally from `static/js/vendor/` and only loads on the
Visualize tool page.

**SEO:** every page sets its own title, meta description and canonical URL via
`Layout(...)`. Converter landing pages get their unique copy from
`app/routes/landing_content.py` (column mappings, common problems, FAQs) plus
JSON-LD (SoftwareApplication, BreadcrumbList, FAQPage, HowTo). Private pages
(settings, expired downloads, 404) are `noindex`.

Service tools: marketplace payout converter, bank statement converter, CSV to
invoice, and order CSV to sales tax by state.

Run the tests with `python -m pytest tests -q`.

## What changed from the original app

### A real security fix

The previous version passed the **raw filesystem path** of a temp file back to
the browser in a hidden form field (`temp_file`) and read it back unchecked on
the next request (`Path(form["temp_file"])`). Anyone could edit that field in
devtools and get the server to read or overwrite an arbitrary path.

This rebuild closes that: `app/core/session_store.py`'s `DatasetStore` is the
only thing that ever turns a token into a path. Every upload and every
generated result is registered under a random, server-generated UUID token.
Templates and forms only ever see the token — nothing derived from user input
is used to build a `Path` anywhere in the app. I verified this with a live
test: a forged/expired token or a `../../` style token both fail safely
(expired-link page / 404) instead of touching the filesystem.

### Validation-first uploads

- Extensions are checked against an allow-list (and per-tool `accept` list).
- Uploads are read in capped chunks (`core/uploads.py`) so a client can't force
  the server to buffer an arbitrarily large file into memory before rejecting it.
- Parsed dataframes are capped on rows/columns (`config.MAX_ROWS` /
  `MAX_COLUMNS`) to prevent memory exhaustion from a huge or malformed file.
- A file with a valid extension but garbage/corrupted content gets a friendly
  error instead of a stack trace.
- A lightweight in-memory rate limiter (`core/rate_limit.py`) throttles
  uploads/operations per IP.
- A background janitor thread (`core/cleanup.py`) purges expired temp files
  every few minutes, so nothing accumulates indefinitely — the original app's
  `/temp` directory had ~1.5MB of orphaned files from interrupted sessions.

### The Tool Registry architecture

Every operation is a `BaseTool` subclass in `app/tools/`, registered with a
`@tool` decorator. The dynamic routes in `app/routes/tools.py` are the entire
routing surface for every tool — `GET/POST /tool/{slug}`, `POST
/tool/{slug}/apply`, `GET /download/{token}` — and never need to change when a
tool is added. Compare that to the original, where each of the 9 tools had its
own ~80-line route file duplicating upload handling, preview rendering, and
download logic almost verbatim.

Adding a new tool is now just:

```python
# app/tools/my_new_tool.py
from app.core.registry import BaseTool, tool

@tool
class MyNewTool(BaseTool):
    slug = "my-new-tool"
    title = "My New Tool"
    description = "..."
    icon = "✨"
    category = "Clean"

    def process(self, df, form):
        return df  # your pandas logic here
```

...then add it to the import list in `app/tools/__init__.py`. Tools that need
extra input (a column picker, a text field) implement `render_controls`; see
`app/tools/filter_rows.py` for an example.

### 16 tools across 5 categories

| Category  | Tools |
|-----------|-------|
| Convert   | CSV → Excel, Excel → CSV, CSV → JSON, JSON → CSV |
| Clean     | Remove Duplicates, Remove Empty Rows/Columns, Trim Whitespace, Fill Missing Values, Find & Replace |
| Transform | Change Column Type, Rename Columns, Split Column |
| Organize  | Sort Rows, Filter Rows |
| Analyze   | Visualize (bar/line/pie/doughnut/scatter/histogram via Chart.js) |

Fill Missing Values, Find & Replace, Change Column Type, Split Column, the two
JSON conversions, and Visualize are new — beyond the original 9 tools.

### Automatic Data Summary

Every upload gets an automatic, collapsible summary drawer (`app/components/summary.py`
+ `app/dataframes/profiling.py`): row/column counts, memory footprint,
duplicate-row count, and a per-column breakdown (type, % missing, distinct
count, and mean/median/min/max for numeric columns or top value/frequency for
text columns).

### Modern UI

Tailwind (via CDN) instead of the previous ad hoc styling, a data table with
type badges (`INT`/`FLOAT`/`TEXT`/`DATE`/`BOOL`), a drag-and-drop upload
dropzone, and toast notifications (driven by htmx's `HX-Trigger` header — see
`app/core/toast.py` and `static/js/app.js`) so every operation gives clear
feedback ("Removed 1 duplicate row", error messages, etc.) without a page reload.

## Project layout

```
app/
  config.py            # all limits/settings, overridable via env vars
  core/                 # registry, session store, security, rate limiting, cleanup
  dataframes/           # pure pandas logic: io, profiling, cleaners, transformers, charting
  components/           # FastHTML UI components
  routes/               # home, about, contact, privacy, and the dynamic tool routes
  tools/                 # one small file per tool
static/
  css/app.css            # form controls, htmx indicator states, dropzone, toasts
  js/app.js              # toast rendering + drag-and-drop
main.py                  # wires it all together
```

## Known follow-ups (not implemented, for scope reasons)

- The rate limiter and dataset store are in-memory and per-process — fine for a
  single instance, but would need a shared backend (Redis, etc.) behind a
  multi-process/multi-node deployment.
- No CSRF token is issued on forms. Risk is low here (no auth/cookies gating
  anything sensitive), but it's worth adding if accounts are introduced later.
- Excel files with multiple sheets currently load only the first sheet.
