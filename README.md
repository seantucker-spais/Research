# Sean Tucker Research

Public research portfolio. The GitHub Pages site publishes the static `docs/` directory from main.

- [Research catalog](docs/research.json): authoritative data for the site.
- [Publishing protocol](PUBLISHING.md): approved conversation-to-publication workflow.
- [Schema](schema/research.schema.json): catalog contract.
- `python tests/check.py`: local structural checks.
- `python tests/browser.py`: responsive Chromium smoke tests (requires Playwright and its Chromium install).
- `python -m http.server 8000 --directory docs`: local preview.

Source projects are independent; public artifacts link to pinned repository snapshots where possible. Private projects are represented only by short research-direction descriptions. No employer-specific material is included. The DCG/E example is a pinned public sample snapshot to support an offline map preview, not live data.
