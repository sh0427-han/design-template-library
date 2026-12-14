# Repository Guidelines

## Start with the authoring workflow

For lessons, presentations, or reports, follow the [authoring workflow](docs/REFERENCE_REUSE_WORKFLOW.md#첨부-강의를-새로-만들거나-수정할-때), including requests that start with a repository URL. Read the [design system](DESIGN_SYSTEM.md) and [pattern catalog](TEMPLATE_CATALOG.md), then inspect the selected HTML/CSS and preview.

## Repository scope

- `templates/html/` holds eight canonical patterns, shared styles, and local fonts and images in `assets/`.
- `templates/starters/` holds copyable decks. `templates/dual-mode-learning/` holds [shared viewers](templates/dual-mode-learning/MODES.md). Scroll and Slide use the same editable HTML, calculations, and interactions.
- `examples/` holds reuse trials, `scripts/` holds checks, and `previews/` holds browser evidence. Use the [document map](docs/DOCUMENTATION_MAP.md) to find the rules for each area.

## Coding style and naming

Preserve course-specific styling and unrelated templates. Use two spaces for new HTML/CSS/JS, four for Python, and lowercase kebab-case for deck IDs and files. Reuse `styles.css` tokens, local Pretendard Variable, and `-1pt` tracking. Keep one concept per slide, use short Korean titles, and credit external figures. Verify data and diagrams against the [page specifications](docs/REFERENCE_PAGE_SPECS.md).

## Development commands

From the root, `python -m http.server 8000` serves `/templates/html/index.html`. For browser checks, use Python 3.11+ and Node.js. Run `python -m pip install playwright Pillow` and `python -m playwright install chromium`.

| Changed area | Checks |
| --- | --- |
| Docs or instructions | Run `git diff --check` and `python scripts/check_documentation.py`. Verify changed guidance against the source. |
| Authored deck | Run `python scripts/verify_starters.py --deck templates/starters/lecture`, substituting the actual deck folder. |
| Shared styles, viewers, or references | Run `python scripts/check_sources.py` for JavaScript syntax and font assets, then `python scripts/verify_starters.py` for starter regressions. Select reference regressions from the [review guide](docs/REFERENCE_REVIEW_GUIDE.md). |

## Testing guidelines

Keep reusable checks in `scripts/` and follow the existing `check_*.py` or `verify_*.py` naming. The deck check reads expected styles from `typography.json`. For visual changes, use Playwright and Chromium to render both modes at 1600×950, 1440×810, 1366×768, and 1280×720. Check actual fonts, typography, clipping, calculations, and applicable keyboard controls on the changed pages. Record what you verified.

For new figures, choose the pattern from the catalog and define its input, transformations, outputs, and boundary cases before drawing. Use Diagram Design for SVG geometry and Playwright MCP for live browser checks when available. Reuse local fonts and distinguish teaching fixtures from measurements. See the [Vision AI examples](examples/vision-visualizations/README.md) for linked calculations and charts.

## Commits and pull requests

Use imperative subjects such as `Add lesson typography checks`. Publish to `sh0427-han/design-template-library` through `배포용`. Summarize the change, checks, and limits in the PR. Link related issues and include browser previews for visual changes. Update the catalog for template changes. Merge to `main` after explicit approval.
