# Context

### by batcoif · v0.1

A small, dark, custom-built web browser with vertical tabs, a start page that remembers where you were, and a settings suite that stays out of the way.

No accounts. No sync. No telemetry. Just the web, with your context.

![Context start page](docs/context-start.png)

---

## Run it

1. Make sure **Python 3.10 or newer** is installed ([python.org](https://www.python.org/downloads/), tick "Add python.exe to PATH").
2. Double-click **`run_context.bat`**.
3. The first launch creates a private Python environment at `%USERPROFILE%\ContextBrowser\venv` and installs PySide6 into it. This is a one-time download of roughly 250 MB.
4. Context opens. No administrator rights are needed at any point.

If the window does not appear, run **`run_context_debug.bat`** to keep a console open with the error output.

## What's in v0.1

- **Custom dark chrome** — frameless window, vertical tab rail, one configurable accent colour, compact rail mode, and a start page built from scratch.
- **Real Chromium browsing** via Qt WebEngine — JavaScript, cookies, local storage, downloads, HTTPS, and `target="_blank"` popups (which open in new tabs).
- **Tabs** — new/close/reopen, middle-click close, duplicate, close others, tab cycling, and optional session restore.
- **Address bar** — type a URL or a search, with your chosen search engine, an HTTPS indicator, and a bookmark star.
- **Start page** — live clock, greeting, search, quick links, and recents pulled from local history.
- **Bookmarks and history** — stored locally, with menus and clear controls.
- **Downloads** — always asks where to save, then confirms with a toast.
- **Find in page** with match counts, **zoom**, and **fullscreen**.
- **Settings suite** — General, Appearance, Privacy, About. Changes save instantly. Version `v0.1` is shown throughout.

## Keyboard shortcuts (quick list)

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | New tab |
| `Ctrl+W` | Close tab |
| `Ctrl+Shift+T` | Reopen last closed tab |
| `Ctrl+L` / `Alt+D` | Focus the address bar |
| `Ctrl+R` / `F5` | Reload |
| `Alt+Left` / `Alt+Right` | Back / forward |
| `Ctrl+D` | Bookmark this page |
| `Ctrl+F` | Find in page |
| `Ctrl+,` | Settings |
| `F11` | Fullscreen |

The full shortcut table, settings reference, data paths, architecture notes and the update log live in **[DOCUMENTATION.md](DOCUMENTATION.md)**.

## Where things live

- Preferences, history and bookmarks: `%APPDATA%\batcoif\Context\`
- Cache: `%LOCALAPPDATA%\batcoif\Context\cache\`
- Browser profile (cookies etc.): `%APPDATA%\batcoif\Context\profile\`
- Python environment: `%USERPROFILE%\ContextBrowser\venv\`

## Uninstall / reset

- **Reset preferences:** close Context and delete `%APPDATA%\batcoif\Context\settings.json`.
- **Full reset:** delete the `%APPDATA%\batcoif\Context` and `%LOCALAPPDATA%\batcoif\Context` folders.
- **Uninstall:** delete this project folder, `%USERPROFILE%\ContextBrowser`, and the two data folders above.

Context v0.1 · © 2026 batcoif · Built with Python, PySide6 and Chromium.
