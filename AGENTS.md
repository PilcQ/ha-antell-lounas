# AGENTS.md

## Common rules (same in every PilcQ repo)

- Do not read the whole repository. Start with the files under "What to read first" and read more only when the task needs it.
- Search large files before reading them, and read only the relevant part.
- For bugs, find the cause first: read the failing code and every caller. For security reviews, read all related code.
- Make the smallest change that solves the task. No unrelated refactoring or new dependencies without asking.
- Run the tests before saying a change works. Say what you could not run.
- The repo is public: never commit secrets, private keys, tokens or personal data.
- Work on a branch and open a pull request. Do not push to `main`, tag or release without permission.
- Update `README.md` when behaviour, setup or files change.

## What to read first

Antell lounas: Home Assistant integration and card for Antell lunch menus, plus a phone web app.

1. `README.md` (only the sections the task needs)
2. `custom_components/antell_lounas/manifest.json`
3. `custom_components/antell_lounas/__init__.py`
4. `custom_components/antell_lounas/coordinator.py` (data flow)

## Where things are

- Paths below are in `custom_components/antell_lounas/` unless they start with a folder name.
- Menu reading: `api.py`, `parser.py`
- Card: `frontend/antell-lounas-card.js`
- Web app: `app/` (build rules in `CLAUDE.md`)
- Translations: `translations/` (change every language together); tests: `tests/`

## Test

```bash
pip install -r requirements_test.txt
pytest
```

## Do not break

- A release needs the same version in `manifest.json`, `USER_AGENT` in `const.py`, `CARD_VERSION` in the card, plus `CHANGELOG.md` and `.github/release-notes/vX.Y.Z.md`.
- A new version in `custom_components/antell_lounas/manifest.json` on `main` publishes a release automatically. Change the version only when a release is wanted.
- Changes on `main` to `app/`, `parser.py`, `manifest.json` or the card also publish the web app (`.github/workflows/app.yml`).
- Distribution is the Home Assistant Marketplace, not HACS. Once accepted to the Marketplace, the major version is at least 1.
- Releases are GitHub Releases with a downloadable file attached.
- `README.md` keeps its badges and, at the bottom, the support info with the Buy Me a Coffee (pilcq) link and badge.
