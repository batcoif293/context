# Context — Documentation

**Context v0.3** · by **batcoif** · Last updated **7 December 2026**

Context is a simple, dark-themed web browser built around three switchable layouts, a personal start page, and a small settings suite. It runs on the Chromium engine through Qt WebEngine, and everything is stored locally on your machine.

This file covers:

- Quick start and first-run instructions
- Interface tour
- Complete feature list
- Keyboard shortcuts
- Settings reference
- Data and privacy details
- Troubleshooting and reset instructions
- Project architecture for future changes
- The update log (what changed in each version)

---

## 1. Quick start

### Requirements

| Requirement | Details |
| --- | --- |
| Operating system | Windows 10 or 11 (tested on Windows 11) |
| Python | 3.10 or newer, available as `python` or `py -3` |
| Disk space | About 250–300 MB for the PySide6/Qt WebEngine runtime |
| Permissions | **None.** Nothing is installed to Program Files and no UAC prompt appears |
| Internet | Required on first launch to download PySide6, and of course for browsing |

### First launch

1. Double-click **`run_context.bat`**.
2. On the first run, the launcher:
   - creates a private virtual environment at `%USERPROFILE%\ContextBrowser\venv`;
   - installs the packages in `requirements.txt` (PySide6) into that environment;
   - starts Context with `pythonw.exe`, so no console window lingers.
3. Later launches skip setup and open in a second or two.

If setup fails, run **`run_context_debug.bat`**. It uses the same environment but keeps a console window open and pauses on exit so you can read the error.

### Running from source (developers)

```bat
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
python -m context_browser
```

You can also run `python -m context_browser` directly with any Python environment that has PySide6 installed.

---

## 2. Interface tour

![Context start page](docs/context-start.png)

### Title bar

- **CONTEXT** wordmark, the scan-frame logo, and **by batcoif**.
- In **Context Studio** and **Context Flow**, your tabs sit inline in this same bar, between the wordmark and the window buttons. There is no second bar.
- A **v0.3** chip; click it to open the About page in Settings.
- Custom minimise, maximise/restore, and close buttons.
- Drag the bar to move the window; double-click it to maximise or restore.

### Layouts at a glance

Context ships with three layouts. Switch them any time in **Settings → Layouts**; the change is instant, keeps your open tabs, and is remembered.

| Layout | Tabs | Tools |
| --- | --- | --- |
| **Context Default** | Vertical list down the left rail; optional compact rail. | Full-width rail with labelled buttons. |
| **Context Studio** | Inline in the title bar, scrolling sideways when they overflow. | Thin, icon-only rail; utilities sit at the bottom. |
| **Context Flow** | Inline in the title bar, same as Studio. | No side rail; a slim bottom dock holds the tools. |

![Context Studio layout](docs/context-studio.png)

![Context Flow layout](docs/context-flow.png)

### Vertical tab rail (Context Default)

- **New tab** button at the top.
- One rounded entry per tab, with the site favicon (or a generated letter tile) and an elided title.
- The active tab gets an accent-tinted background and an accent bar.
- Close with the `×` button, a middle-click, or the tab's right-click menu (Close, Duplicate, Close others, New tab).
- Bottom rail buttons: **Bookmarks**, **History**, **Downloads** (opens the folder), **Settings**.
- `Context v0.3` is printed at the bottom.

### Inline tabs (Context Studio and Context Flow)

- The tab list moves up into the title bar, so tabs share the row with the wordmark and window buttons. The bar grows slightly to fit them.
- A **+** button at the end of the row opens a new tab.
- Each tab is a rounded pill with the site favicon and title; the active tab is accent-tinted.
- The row scrolls with the mouse wheel when tabs overflow.
- Right-click a tab for Close, Duplicate, Close others, and New tab.
- **Context Studio** keeps a thin, icon-only side rail. The **Focus** button sits at the top; Bookmarks, History, Downloads, and Settings are pushed to the bottom of the rail.
- **Context Flow** removes the side rail entirely. The **Focus** button and the other tools live in a slim bottom dock, next to a small version label.
- The same tab list is reused in every layout, so switching never loses tab state or history.

### Toolbar

- Back, forward, reload, and home.
- Rounded address bar:
  - a search icon on new tabs, a lock for HTTPS, or a globe for plain HTTP;
  - type a URL, domain, `localhost` address, or search words and press `Enter`;
  - the star on the right bookmarks or unbookmarks the current page.
- The three-dot menu on the right contains new tab, reopen, bookmarks, history, downloads folder, zoom, find, settings, about, and quit.

### Content area

- A thin accent loading bar appears under the toolbar while pages load.
- Find-in-page bar slides in under the toolbar when you press `Ctrl+F`.
- Toasts appear in the bottom-right for bookmarks, downloads, zoom changes, and cleared data.
- **App fullscreen** (`F11`) hides the title bar, side rail or dock, and toolbar. Press `F11` or `Esc` to return.
- **Focus mode** (Context Studio and Context Flow) hides all chrome and fills the screen with the page. A single translucent back button sits in the top-left; `Esc` leaves focus. The button goes back through history when possible, then leaves focus. It is hosted in its own tiny overlay window above the page, so the page's native surface can never cover it or swallow its clicks.
- **Site fullscreen** — when a page requests fullscreen itself (such as a video player), Context accepts it, hides its chrome, and restores your previous window size when the site exits. The floating back button hides while the site owns the screen.

![Focus mode](docs/context-focus.png)

### Start page

Every new tab opens the Context start page:

- live clock and date (can be hidden in Settings);
- time-based greeting;
- large search field, which uses your selected search engine;
- quick links to YouTube, GitHub, Reddit, Wikipedia, Twitch, and Spotify;
- **Jump back in** — your most recent pages from local history;
- a shortcut to Settings (`Ctrl+,`);
- version and shortcut hints in the footer.

The start page is generated locally. It does not call any Context server, because there isn't one.

---

## 3. Features

### Tabs

- New tabs via the rail/top-strip button, `Ctrl+T`, the menu, or `target="_blank"` / `window.open` links.
- Popups open as real Context tabs and load immediately.
- Reopen the last closed tab with `Ctrl+Shift+T` (up to 20 remembered).
- Cycle with `Ctrl+Tab` and `Ctrl+Shift+Tab`.
- Jump to a tab with `Ctrl+1` … `Ctrl+8`; `Ctrl+9` selects the last tab.
- Closing the final tab opens a fresh start page instead of quitting the app.
- Active tab title and favicon update live.

### Layouts and focus

- **Settings → Layouts** switches between **Context Default** (vertical rail), **Context Studio** (inline title-bar tabs + thin rail), and **Context Flow** (inline tabs + bottom dock). Each option is shown as a small hand-painted mock-up, not a screenshot.
- Switching layouts moves the same tab list between the sidebar and the title bar, so tabs, history, and scroll position survive every change.
- **Context Studio** puts the tab list inline in the title bar and keeps a thin, icon-only rail. The utility buttons sit at the bottom of the rail.
- **Context Flow** keeps the inline tabs but drops the rail; its tools live in a slim bottom dock.
- **Focus mode** is available in Context Studio and Context Flow. Enter it with the focus button or `Ctrl+Shift+F`. It fills the window with the page and leaves one translucent back button.
- The back button goes back through page history when possible; otherwise it leaves focus. `Esc` also leaves focus.
- The floating button lives in its own small tool window above the page, so the web view's native render surface cannot sit on top of it or steal its clicks.
- Switching back to Context Default, or ending focus, restores the normal chrome and prior window size.
- Site-requested fullscreen works in all layouts and temporarily hides the floating back button.

### Address bar

Context decides between URL and search automatically:

| You type | Context does |
| --- | --- |
| `example.com` | Opens `https://example.com` |
| `http://localhost:3000` | Opens it as a local address |
| `127.0.0.1:8000/test` | Opens `http://127.0.0.1:8000/test` |
| `https://github.com` | Opens it directly |
| `hello world` | Searches with your chosen engine |
| `mailto:someone@example.com` | Hands off to your default mail app |
| `file:///C:/...` | Opens a local file |

Security indicator:

- **Lock** (accent colour) = HTTPS.
- **Globe** = HTTP or another scheme.
- **Search** = the Context start page.

### Bookmarks

- Click the star, press `Ctrl+D`, or use the Bookmarks menu.
- Bookmarks are toggled: clicking again removes the current page.
- The Bookmarks rail button lists up to 25 saved pages.
- "Remove all bookmarks…" asks for confirmation.
- The star is disabled on the start page and other non-web pages.

### History

- Recorded automatically when a page finishes loading, if **Save browsing history** is enabled.
- Duplicate consecutive visits within 30 seconds are merged.
- Up to 2,000 entries are kept; the newest 18 appear in the History menu, and the newest unique pages feed the start page.
- `Ctrl+H` opens the history menu.
- Clear it from the History menu or Settings → Privacy.

### Downloads

- Any Chromium download opens a **Save file** dialog, starting in your configured downloads folder (system Downloads by default).
- After saving, a toast tracks the start and completion.
- The **Downloads** rail button or `Ctrl+J` opens the folder.
- Failed or cancelled downloads show a toast. No persistent download history is kept in v0.3.

### Find in page

- `Ctrl+F` opens the find bar.
- Type to search as you go.
- `Enter` / the down button finds the next match; `Shift+Enter` / the up button finds the previous one.
- The count shows `current of total`, or **No matches**.
- `Esc` or the `×` closes the bar.

### Zoom and fullscreen

- `Ctrl+=` zoom in, `Ctrl+-` zoom out, `Ctrl+0` reset to 100%.
- Zoom is per tab and persists while that tab is open.
- `F11` toggles app fullscreen; `Esc` exits.
- Pages can request fullscreen themselves (video players, games, presentations). Context accepts the request, hides its chrome, and restores the window when the page exits. The focus back button hides during site fullscreen.
- To leave a site's fullscreen, use the site's own exit control or press `Esc`; the page then returns control to Context.

### Startup modes

Set in Settings → General:

- **New tab page** — opens the Context start page.
- **Open my homepage** — opens the URL you set as your homepage.
- **Restore last session** — reopens the web pages that were open when you last closed Context. Start pages and `about:blank` are not saved.

The **home** button opens your homepage if one is set, otherwise the start page.

---

## 4. Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | New tab |
| `Ctrl+W` | Close current tab |
| `Ctrl+Shift+T` | Reopen the last closed tab |
| `Ctrl+Tab` | Next tab |
| `Ctrl+Shift+Tab` | Previous tab |
| `Ctrl+1` … `Ctrl+8` | Select tab 1–8 |
| `Ctrl+9` | Select the last tab |
| `Ctrl+L` / `Alt+D` | Focus and select the address bar |
| `Ctrl+R` / `F5` | Reload |
| `Ctrl+Shift+R` | Reload bypassing the cache |
| `Alt+Left` | Back |
| `Alt+Right` | Forward |
| `Ctrl+D` | Bookmark / unbookmark current page |
| `Ctrl+H` | Open the history menu |
| `Ctrl+J` | Open the downloads folder |
| `Ctrl+F` | Find in page |
| `Ctrl+=` | Zoom in |
| `Ctrl+-` | Zoom out |
| `Ctrl+0` | Reset zoom to 100% |
| `Ctrl+,` | Open Settings |
| `Ctrl+Shift+Delete` | Open Settings → Privacy |
| `Ctrl+Shift+F` | Enter focus (Context Studio or Context Flow) |
| `F11` | Toggle app fullscreen |
| `Esc` | Leave focus, exit fullscreen, or close the find bar |
| `Ctrl+Q` | Quit Context |
| `Enter` (start page) | Search or open what you typed |
| `Shift+Enter` (find bar) | Previous match |
| Middle-click a tab | Close it |

Window controls: double-click the title bar to maximise/restore. Drag window edges to resize.

---

## 5. Settings reference

Open Settings with `Ctrl+,`, the gear in the tab rail, or the three-dot menu. Every change saves immediately.

![Context settings](docs/context-settings.png)

### General

| Setting | What it does |
| --- | --- |
| **When Context opens** | New tab page, homepage, or restore last session. |
| **Homepage** | Used by the home button and the "Open my homepage" startup option. Leave blank to use the start page. |
| **Search engine** | DuckDuckGo, Google, Brave Search, Startpage, Bing, or Ecosia. Used for text typed into the address bar or start page. |
| **Downloads folder** | Starting folder for the save dialog. **Choose…** picks a folder; **Reset** returns to the system Downloads folder. |

### Layouts

![Layouts settings](docs/context-layouts.png)

| Setting / action | What it does |
| --- | --- |
| **Context Default** | Vertical tab rail on the left with the full labelled side menu. Keeps the compact-rail option. |
| **Context Studio** | Tabs inline in the title bar with a thin, icon-only side rail; utilities sit at the bottom. |
| **Context Flow** | Tabs inline in the title bar, no side rail, and tools in a slim bottom dock. |
| **Focus** | Fills the window with the page and leaves a translucent back button. Available in Context Studio and Context Flow, from the focus button or `Ctrl+Shift+F`. |

Each layout is illustrated with a hand-drawn preview that updates with your accent colour. Changing layout applies immediately and saves to `settings.json`. Focus always exits back to the normal chrome. Site fullscreen is independent of focus and works in all three layouts.

### Appearance

![Appearance settings](docs/context-appearance.png)

| Setting | What it does |
| --- | --- |
| **Accent colour** | Eight presets (Mint, Ember, Voltage, Magenta, Cyan, Violet, Gold, Frost) plus **Custom…** for any colour. Updates the chrome, active tab, icons, start page, buttons, and toasts instantly. |
| **Compact tab rail** | Narrows the Context Default sidebar to icons only. Tab titles and close buttons hide; hover tooltips and middle-click still work. Unavailable in Context Studio and Context Flow, which don't use a full sidebar. |
| **Show the clock on the start page** | Hides the clock/date block when off. |

Compact rail mode keeps every action in reach:

![Compact tab rail](docs/context-compact.png)

### Privacy

| Setting / action | What it does |
| --- | --- |
| **Save browsing history** | When off, page visits are not written to history. Existing history is not deleted. |
| **Clear history** | Deletes all history after confirmation and refreshes start-page recents. |
| **Clear cookies & site data** | Deletes cookies and visited links, signing you out of most sites. Local storage is not included in v0.3. |
| **Clear cache** | Removes the HTTP cache. Pages re-download their resources next time. |
| **Clear all browsing data** | History, cookies, visited links, and cache together, after confirmation. |
| **Open data folder** | Opens `%APPDATA%\batcoif\Context`. |
| **Open documentation** | Opens this file in your default Markdown/editor app. |

### About

![About Context](docs/context-about.png)

- Logo, name, **v0.3**, and "by batcoif".
- Build details: version, available layouts, Qt WebEngine version family, Python/PySide6, and the data folder.
- **Open documentation** and **Open data folder** buttons.
- The dialog footer confirms that preferences are stored on this device only.

---

## 6. Data, privacy and permissions

### What is stored, and where

| Data | Location |
| --- | --- |
| Settings (`settings.json`) | `%APPDATA%\batcoif\Context\` |
| History (`history.json`) | `%APPDATA%\batcoif\Context\` |
| Bookmarks (`bookmarks.json`) | `%APPDATA%\batcoif\Context\` |
| Browser profile: cookies, local storage, visited links | `%APPDATA%\batcoif\Context\profile\` |
| HTTP cache | `%LOCALAPPDATA%\batcoif\Context\cache\` |
| Python runtime and PySide6 | `%USERPROFILE%\ContextBrowser\venv\` |

### Privacy summary

- No analytics, telemetry, accounts, or sync. Context does not contact batcoif or any project server.
- History, bookmarks, and settings are plain JSON on your computer.
- The start page is generated locally. Its quick links only navigate when you click them.
- The start page uses local history to show **Jump back in**, but only the most recent unique pages, and only on your machine.
- Clearing site data removes cookies, visited links, and cache; local storage for sites is not cleared in v0.3.
- Qt WebEngine uses the Chromium network stack. Keep PySide6 updated to receive Chromium security fixes (see Troubleshooting).

### Permissions / admin

Context never asks for administrator rights:

- PySide6 installs into a user-owned virtual environment.
- All app data goes to the current user's AppData folders.
- No services, scheduled tasks, drivers, or registry hives are installed.

If you delete the whole project, the only leftovers are the data folders and `%USERPROFILE%\ContextBrowser`.

---

## 7. Troubleshooting

### The window never appears

1. Run **`run_context_debug.bat`**.
2. Check that Python 3.10+ is installed: `python --version`.
3. If PySide6 failed to install, delete `%USERPROFILE%\ContextBrowser\venv` and run `run_context.bat` again.
4. Check disk space (300 MB free is comfortable).

### "Could not prepare the data folder"

The AppData folders may be read-only or blocked by a security tool. Check that you can write to:

- `%APPDATA%\batcoif\Context`
- `%LOCALAPPDATA%\batcoif\Context`

### Pages are blank or graphics look wrong

Qt WebEngine uses Chromium's GPU path. Try a software-rendering launch from a command prompt:

```bat
set QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu
run_context.bat
```

If that helps, update your graphics driver. Also try Settings → Privacy → **Clear cache**.

### A site does not work

- Check the lock/globe icon in the address bar.
- Try `Ctrl+Shift+R` to bypass the cache.
- Some sites require features not implemented in v0.3 (extensions, DRM modules, advanced permissions).
- If the page is simply slow, clear the cache or check the site in another browser.

### Settings or history disappeared

- Settings are written on each change to `%APPDATA%\batcoif\Context\settings.json`.
- Check that the folder is writable and that OneDrive/antivirus is not locking the file.
- Context uses atomic writes, so a crash should not leave a half-written file.

### Reset preferences (keep history and bookmarks)

Close Context, delete `%APPDATA%\batcoif\Context\settings.json`, and reopen. The defaults return: Mint accent, new-tab startup, DuckDuckGo, full rail, clock on.

### Full reset

Close Context and delete:

```text
%APPDATA%\batcoif\Context
%LOCALAPPDATA%\batcoif\Context
```

This removes preferences, history, bookmarks, cookies, and cache.

### Uninstall

1. Delete this project folder.
2. Delete `%USERPROFILE%\ContextBrowser`.
3. Optionally delete the two AppData folders above.

### Keep the engine secure

Chromium updates arrive through PySide6. Occasionally run:

```bat
%USERPROFILE%\ContextBrowser\venv\Scripts\python.exe -m pip install --upgrade PySide6
```

Then restart Context.

---

## 8. Project architecture

```text
context-browser/
├─ run_context.bat          One-click launcher; creates the private venv, installs deps
├─ run_context_debug.bat    Same app with a visible console for diagnostics
├─ requirements.txt         PySide6 version range
├─ README.md                Short overview and quick start
├─ DOCUMENTATION.md         This file
├─ docs/                    Screenshots used by the docs
└─ context_browser/
   ├─ __init__.py           Version and author metadata
   ├─ __main__.py           python -m context_browser entry point
   ├─ app.py                QApplication, palette, profile, window startup
   ├─ config.py             Version, search engines, accents, quick links
   ├─ storage.py            Atomic JSON stores for settings/history/bookmarks
   ├─ theme.py              Dark palette and the global Qt stylesheet
   ├─ icons.py              Runtime SVG icons, logo, letter-tile favicons
   ├─ startpage.py          Generates the start page HTML/CSS/JS
   ├─ web.py                Chromium view/page, start-page URL interception
   ├─ window.py             Main window, chrome, layouts, tabs, menus, downloads, find
   ├─ layout_previews.py    Hand-painted mock-ups of the three layouts
   ├─ settings_ui.py        Settings dialog (General/Layouts/Appearance/Privacy/About)
   └─ widgets.py            Title bar, tab item, resize handles, toast
```

### How the pieces fit

- **`app.py`** creates the QApplication, dark Qt palette, named persistent `QWebEngineProfile`, then the `MainWindow`.
- **`window.py`** owns tab state: each tab is a `ContextView`, a `TabItem` widget in a `QListWidget`, and an item in a `QStackedWidget`. Chrome is synchronised from the active tab. `apply_layout()` moves the same `QListWidget` between the sidebar and the title-bar tabs area, so tabs and history are never rebuilt. It also coordinates app fullscreen, focus mode, and site fullscreen through `_update_chrome_visibility()`.
- **`layout_previews.py`** paints the three layout mock-ups with `QPainter`. They follow the accent colour and carry no screenshots or external images.
- **`web.py`** wraps `QWebEngineView`. It enables Chromium fullscreen support, and `window.py` connects `QWebEnginePage.fullScreenRequested` so a page can take over the window. It also intercepts main-frame navigations to `https://context.start/...` so the locally generated start page can trigger search, quick links, and settings without a network request or a JS bridge.
- **`startpage.py`** returns one self-contained HTML document (inline CSS and JS, no external assets). Accent colours, recents, and the clock setting are injected at generation time.
- **`storage.py`** keeps three small JSON documents and writes them atomically (write temp file, then replace).
- **`settings_ui.py`** is frameless and modal, auto-saves each control, and calls back into the window for live appearance/layout/compact changes and data clearing.
- **`theme.py`** builds one global stylesheet from an accent colour. `apply_appearance()` rebuilds it, re-renders accent icons, and reloads open start pages. Additional QSS covers the inline title-bar tabs, thin Studio rail, Flow bottom dock, layout cards, floating focus button, and disabled primary buttons.

### Adding a search engine

Edit `SEARCH_ENGINES` in `context_browser/config.py` with a display name and a query URL containing `{q}`. It appears in Settings automatically.

### Adding a quick link

Edit `QUICK_LINKS` in `context_browser/config.py`: `(display name, URL, one-letter mark)`. The start page rebuilds it on the next new tab or accent change.

### Changing the version

1. Update `VERSION` in `context_browser/config.py`.
2. Update the version strings in this document and the README.
3. Add an entry to the **Update log** below.
4. Optionally update `__version__` in `context_browser/__init__.py`.

### Design tokens

- Background `#08090c`, title bar `#0b0d11`, sidebar `#0c0f14`, panels `#11141b`/`#151a22`, borders `#222833`.
- Text `#e7ecf5`, muted `#8b93a7`.
- Default accent **Mint** `#00e6a8`; all accent tints are derived at runtime.
- Typography: Segoe UI Variable Text / Segoe UI, with Bahnschrift for the wordmark.
- Shape language: rounded 9–19 px, subtle 1 px borders, no heavy shadows or glass effects.

---

## 9. Known limitations (v0.3)

- Windows-focused launchers. The Python app itself is cross-platform, but the `.bat` setup files are Windows-specific.
- No extensions, accounts, sync, or cloud features.
- No private/incognito window yet.
- No tab drag-to-reorder or tab groups; this applies to all three layouts.
- Focus mode is available in Context Studio and Context Flow, but not Context Default.
- Inline tabs scroll but do not pin or group.
- Site fullscreen depends on the page's own controls; Context cannot force a site to exit fullscreen, though `Esc` generally does.
- No built-in download manager/history; downloads prompt every time.
- No print dialog, password manager, autofill, or media controls.
- Local storage is not cleared by Privacy actions (cookies, cache, visited links and history are).
- Session restore only reopens `http://` and `https://` tabs.
- No automatic updates. Updating the PySide6 package updates the Chromium engine.
- No built-in ad blocker or tracker blocking beyond Chromium defaults.

---

## 10. Roadmap

Planned ideas for later versions (not commitments):

- **v0.4** — address-bar suggestions from history/bookmarks; tab drag reorder; download manager; print; per-site zoom memory; start-page bookmark pins; improved keyboard navigation.
- **v0.5** — private window; configurable new-tab layout; better session manager; optional "open quick links in new tab"; theme presets beyond accent.
- **Later** — extension support exploration (constrained by Qt WebEngine), media controls, PWA-style shortcuts, Linux/macOS launch scripts.

---

## 11. Update log

Each release gets an entry with the date and a plain-language summary of what changed, what was fixed, and anything that affects how the browser is used. Bump `VERSION` in `context_browser/config.py` before shipping.

### v0.3 — 7 December 2026 — Full flow

**Added**

- **Context Flow**, a third layout: inline title-bar tabs, no side rail, and every tool in a slim bottom dock.
- **Hand-painted layout mock-ups** on the Layouts page. Each option now shows a tiny custom-drawn browser window (tabs, rail, dock, page) instead of a text description; the artwork follows the accent colour.

**Changed**

- **Context Studio tabs now sit inline in the title bar**, sharing the row with the wordmark and window buttons. The separate tab strip bar is gone.
- Studio utility buttons are pushed to the **bottom of the side rail** again, leaving Focus alone at the top.
- **Focus mode now works in Context Flow as well as Context Studio.** The old "Studio focus" section was removed from Layouts; focus is reachable from the Studio rail or Flow dock button, or `Ctrl+Shift+F`.
- The focus/exit button now lives in a **small owned overlay window above the page**, so the web view's native surface cannot cover it or swallow its clicks. Earlier in-window placements looked right but lost the click to `Chrome_RenderWidgetHostHWND`.
- The focus button's icon switches between **back** and **restore** depending on whether page history is available.

**Fixed / housekeeping**

- Switching layouts reuses the same tab list and shows it immediately, so the title bar is never blank on the first switch into Studio or Flow.
- Compact-rail and focus availability now follow the active layout instead of only Studio.
- Version, About, start page, and documentation all show **v0.3**.

### v0.2 — 7 December 2026 — Studio lights

**Added**

- **Layouts** settings page with two instant, remembered options: **Context Default** and **Context Studio**.
- **Context Studio** moves tabs into a horizontally scrollable top strip and collapses the side menu to a thin, icon-only rail.
- **Studio focus** button in the Studio rail and `Ctrl+Shift+F`: hides every tab and control, fills the window with the page, and leaves one translucent back button.
- Focus back button walks page history when possible, otherwise leaves focus; `Esc` also exits.
- Floating back button hides while a site owns the screen.

**Fixed / changed**

- Website-requested fullscreen now works: `QWebEnginePage.fullScreenRequested` is accepted, chrome is hidden, and the previous window state is restored on exit. This covers YouTube video fullscreen and similar players.
- App fullscreen, Studio focus, and site fullscreen now share one chrome-visibility path, so they cannot leave each other in a half-hidden state.
- Compact tab rail is now a Context Default option only; Context Studio is always icon-only.
- Settings pages are now General, Layouts, Appearance, Privacy, About; the title-bar version chip opens About, and `Ctrl+Shift+Delete` still opens Privacy.
- Version, About build details, start-page footer, and documentation all show **v0.2**.

### v0.1 — 7 December 2026 — First light

**Added**

- Context identity: name, scan-frame logo, "by batcoif", and `v0.1` shown in the title bar, tab rail, start page, settings, and About.
- Custom frameless dark window with draggable title bar, custom minimise/maximise/close buttons, edge resizing, and maximised-state icon switching.
- Vertical tab rail with favicons/letter tiles, active accent bar, close buttons on hover/active, middle-click close, and a right-click menu (close, duplicate, close others, new tab).
- Full tab lifecycle: new tab, close tab, reopen closed tab (20 deep), tab cycling, number shortcuts, and popup handling via `target="_blank"`/`window.open`.
- Chromium browsing through Qt WebEngine with a persistent, user-local profile and `Context/0.1` user-agent suffix.
- Address bar: URL vs. search resolution, localhost/IP handling, external scheme hand-off, HTTPS/HTTP/start-page indicator, and bookmark star.
- Locally generated start page: live clock/date, time-based greeting, large search box, six quick links, recent pages, settings shortcut, version footer, and responsive layout.
- Six search engines: DuckDuckGo, Google, Brave Search, Startpage, Bing, Ecosia.
- Bookmarks with toggle star, menu list, remove-all confirmation, and local JSON storage.
- History with automatic recording, duplicate coalescing, 2,000-entry cap, menu, recent-pages feed, and clearing.
- Downloads with save dialog, configurable starting folder, and start/finish/failure toasts.
- Find in page with incremental search, next/previous, match counts, and `Esc`/close.
- Zoom in/out/reset, fullscreen (chrome hidden), and reload/cache-bypass reload.
- Settings dialog: General (startup, homepage, search engine, downloads folder), Appearance (8 accent presets + custom colour, compact rail, start-page clock), Privacy (history toggle, clear history/cookies/cache/all, storage paths, docs shortcut), About (version, build, credits).
- Live accent system that recolours chrome, icons, start pages, buttons, menus, and toasts without restarting.
- Compact tab rail mode.
- Session restore option, with the last session saved on close.
- Local JSON storage with atomic writes and no admin requirements.
- Launchers `run_context.bat` (normal) and `run_context_debug.bat` (console diagnostics), plus first-run dependency setup in a user-owned venv.
- Documentation: README, this full guide, screenshots, feature reference, shortcuts, architecture notes, and troubleshooting.

**Fixed during the v0.1 build**

- Replaced an unreliable Qt-resource JavaScript bridge with direct interception of `https://context.start/...` navigations, so start-page search, quick links and Settings work without a channel.
- Corrected the find-result API to use `activeMatch()` and display accurate match counts.
- Fixed percentage-decoding of quick-link URLs passed from the start page.
- Prevented start pages from being bookmarked or saved to history.
- Fixed the settings header version chip stretching, and made the About page fit its buttons without scrolling.
- Removed a redundant cache subfolder and aligned docs with the real data locations.

**Known at release**

- See the limitations list above.

---

## 12. Credits

- **Context** concept, design, and code: **batcoif**.
- Browser engine: **Qt WebEngine** (Chromium), via **PySide6**.
- Interface framework: **Qt 6**.
- Built as a personal, local-first browser project.

Context v0.3 · © 2026 batcoif · No accounts, no sync, no telemetry.
