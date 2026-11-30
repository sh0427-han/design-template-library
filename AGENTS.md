# Repository Guidelines

## Start with the authoring workflow

For a lesson, technical presentation, or report, follow the [authoring workflow](docs/REFERENCE_REUSE_WORKFLOW.md#첨부-강의를-새로-만들거나-수정할-때), including when the request starts with a repository URL. Before editing, read the [design system](DESIGN_SYSTEM.md) and [pattern catalog](TEMPLATE_CATALOG.md), then inspect the selected HTML/CSS and preview.

## Repository scope

- `templates/html/` contains eight canonical patterns, shared styles, and local fonts and media under `assets/`.
- `templates/starters/` contains copyable decks. `templates/dual-mode-learning/` contains the shared viewers. Publish editable HTML in Scroll and Slide using one content and calculation source.
- `examples/` contains topic-specific trials. `scripts/` contains checks. `previews/` stores rendered evidence, and `docs/` explains [design and validation](docs/DOCUMENTATION_MAP.md).

## Development commands

Run from the repository root. Use Python 3.11+ and Node.js. Install browser dependencies with `python -m pip install playwright Pillow` and `python -m playwright install chromium`.

- `python -m http.server 8000` serves the gallery at `/templates/html/index.html`.
- `python scripts/check_sources.py` checks JavaScript syntax and font assets. `python scripts/check_documentation.py` checks links and documentation contracts.
- `python scripts/verify_starters.py --deck templates/starters/lecture` checks an authored deck using its `typography.json`. `python scripts/verify_starters.py` runs the starter regressions.

## Style and testing

Use two spaces for new HTML, CSS, and JavaScript and four for Python. Match nearby code when editing. Use lowercase kebab-case filenames and deck IDs. Reuse `styles.css` tokens, Pretendard Variable, and global `-1pt` tracking. Keep one concept per slide, use short Korean titles, and credit outside figures nearby. Preserve course-specific styling and follow the [page specifications](docs/REFERENCE_PAGE_SPECS.md) for reference data and figures.

Name checks `check_*.py` or `verify_*.py`. Follow the [viewer contract](templates/dual-mode-learning/MODES.md). With Playwright and Chromium, test both views at 1600×950, 1440×810, 1366×768, and 1280×720. Check actual fonts, role typography, clipping, and applicable calculations and keyboard interactions. Capture previews from running pages. For a [reuse trial](docs/TEMPLATE_REUSE_VALIDATION.md), record sources, exceptions, and coverage.

## Commits and pull requests

Use an imperative commit subject such as `Add lesson typography checks`. Target `sh0427-han/design-template-library` through the `배포용` connection. Keep PRs focused. Describe the change, link related issues when available, and list tests and verification gaps. For template changes, update the catalog and attach rendered previews. Merge to `main` after explicit approval.
