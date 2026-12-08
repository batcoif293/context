"""Generates the Context start page (new tab) as self-contained HTML."""

from __future__ import annotations

import html
import time
from string import Template
from urllib.parse import urlparse

from .config import QUICK_LINKS, VERSION


def _time_ago(timestamp: float) -> str:
    delta = max(1, int(time.time() - float(timestamp or 0)))
    if delta < 60:
        return "just now"
    if delta < 3600:
        return f"{delta // 60}m ago"
    if delta < 86400:
        return f"{delta // 3600}h ago"
    if delta < 604800:
        return f"{delta // 86400}d ago"
    return time.strftime("%d %b", time.localtime(float(timestamp)))


def _domain(url: str) -> str:
    try:
        host = urlparse(url).netloc
        return host[4:] if host.startswith("www.") else host
    except ValueError:
        return url


def _quick_links_html() -> str:
    tiles = []
    for name, url, letter in QUICK_LINKS:
        tiles.append(
            '<a class="quick" href="#" data-url="{url}" onclick="return ctxOpen(this.dataset.url)">'
            '<span class="qmark">{letter}</span>'
            '<span class="qmeta"><b>{name}</b><small>{domain}</small></span>'
            "</a>".format(
                url=html.escape(url, quote=True),
                letter=html.escape(letter),
                name=html.escape(name),
                domain=html.escape(_domain(url)),
            )
        )
    return "\n".join(tiles)


def _recent_html(entries: list[dict]) -> str:
    if not entries:
        return (
            '<div class="empty"><span class="empty-mark">◌</span>'
            "<b>Nothing here yet</b>"
            "<p>Pages you visit will appear here.<br>Recents stay on this device.</p></div>"
        )
    rows = []
    for entry in entries[:6]:
        url = entry.get("url", "")
        title = entry.get("title") or _domain(url) or url
        letter = (_domain(url) or "?").strip()[:1].upper() or "?"
        rows.append(
            '<a class="recent-item" href="#" data-url="{url}" onclick="return ctxOpen(this.dataset.url)">'
            '<span class="fav">{letter}</span>'
            '<span class="rmeta"><b>{title}</b><small>{domain} · {ago}</small></span>'
            '<span class="go">↗</span>'
            "</a>".format(
                url=html.escape(url, quote=True),
                letter=html.escape(letter),
                title=html.escape(title),
                domain=html.escape(_domain(url)),
                ago=html.escape(_time_ago(entry.get("time", 0))),
            )
        )
    return "\n".join(rows)


def build_start_page(
    accent: str,
    accent_text_color: str,
    accent_rgb: str,
    history: list[dict],
    show_clock: bool = True,
    version: str = VERSION,
) -> str:
    now = time.localtime()
    hour = now.tm_hour
    if hour < 5:
        greeting = "Burning the midnight oil"
    elif hour < 12:
        greeting = "Good morning"
    elif hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"
    date_text = time.strftime("%a, %d %b", now)
    clock_text = time.strftime("%H:%M", now)

    template = Template(
        r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>New tab</title>
<style>
  :root {
    --accent: $ACCENT;
    --accent-text: $ACCENT_TEXT;
    --accent-rgb: $ACCENT_RGB;
    --bg: #08090c;
    --panel: rgba(255,255,255,0.032);
    --panel-strong: rgba(255,255,255,0.05);
    --border: rgba(255,255,255,0.075);
    --text: #e9eef7;
    --dim: #aab3c5;
    --muted: #758094;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif;
    overflow-x: hidden;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }
  ::selection { background: rgba(var(--accent-rgb), 0.35); color: #fff; }
  ::-webkit-scrollbar { width: 10px; }
  ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.14); border-radius: 3px; }
  ::-webkit-scrollbar-track { background: transparent; }

  .glow { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
  .orb { position: absolute; border-radius: 50%; filter: blur(90px); opacity: 0.18; }
  .orb.a { width: 640px; height: 640px; background: var(--accent); top: -320px; left: -160px; }
  .orb.b { width: 520px; height: 520px; background: #6c5ce7; bottom: -300px; right: -120px; opacity: 0.10; }

  header {
    position: relative; z-index: 2;
    display: flex; align-items: center; justify-content: space-between;
    padding: 26px 38px 0;
  }
  .brand { display: flex; align-items: center; gap: 11px; }
  .mark { width: 24px; height: 24px; position: relative; }
  .mark::before, .mark::after {
    content: ""; position: absolute; width: 8px; height: 8px;
    border: 2px solid var(--accent);
  }
  .mark::before { top: 0; left: 0; border-width: 2px 0 0 2px; border-radius: 3px 0 0 0; }
  .mark::after { bottom: 0; right: 0; border-width: 0 2px 2px 0; border-radius: 0 0 3px 0; }
  .mark i { position: absolute; inset: 0; margin: auto; width: 5px; height: 5px; border-radius: 50%; background: var(--accent); }
  .wordmark { display: flex; flex-direction: column; line-height: 1.05; }
  .wordmark b { font-family: "Bahnschrift SemiBold", "Segoe UI"; letter-spacing: 3.5px; font-size: 14px; }
  .wordmark span { color: var(--muted); font-size: 10.5px; letter-spacing: 0.4px; margin-top: 3px; }
  .clock { text-align: right; line-height: 1.25; }
  .clock #time { font-size: 21px; font-variant-numeric: tabular-nums; letter-spacing: 1px; }
  .clock #date { color: var(--muted); font-size: 11px; letter-spacing: 1.4px; text-transform: uppercase; }
  body.no-clock .clock { display: none; }

  main {
    position: relative; z-index: 2; flex: 1;
    width: 100%; max-width: 1120px;
    margin: 0 auto; padding: 8vh 40px 40px;
    display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 56px;
    align-items: start;
  }

  .eyebrow {
    color: var(--accent); font-size: 10.5px; letter-spacing: 3px;
    font-weight: 600; margin: 0 0 16px; text-transform: uppercase;
  }
  h1 {
    margin: 0; font-size: clamp(32px, 4.4vw, 54px); line-height: 1.04;
    font-weight: 700; letter-spacing: -1.6px;
  }
  h1 em { font-style: normal; color: var(--accent); }
  .sub { color: var(--muted); font-size: 14.5px; margin: 14px 0 30px; }

  form.search {
    display: flex; align-items: center; gap: 12px;
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 17px; padding: 5px 6px 5px 18px;
    transition: border-color .18s ease, background .18s ease, box-shadow .18s ease;
    box-shadow: 0 18px 60px rgba(0,0,0,0.28);
  }
  form.search:focus-within {
    border-color: rgba(var(--accent-rgb), 0.6);
    background: var(--panel-strong);
    box-shadow: 0 0 0 4px rgba(var(--accent-rgb), 0.08), 0 22px 70px rgba(0,0,0,0.35);
  }
  .sicon { display: flex; color: var(--muted); flex: none; }
  form.search input {
    flex: 1; min-width: 0; background: transparent; border: 0; outline: none;
    color: var(--text); font-size: 15px; font-family: inherit; padding: 15px 0;
  }
  form.search input::placeholder { color: #667084; }
  form.search button {
    flex: none; border: 0; cursor: pointer;
    background: var(--accent); color: var(--accent-text);
    font-family: inherit; font-size: 13px; font-weight: 700;
    border-radius: 12px; padding: 13px 18px;
    transition: transform .15s ease, filter .15s ease;
  }
  form.search button:hover { filter: brightness(1.08); transform: translateY(-1px); }
  .hint { color: #5f6879; font-size: 11.5px; margin: 13px 2px 0; }

  .label {
    color: var(--muted); font-size: 10px; letter-spacing: 2.6px;
    font-weight: 600; margin: 38px 0 13px; text-transform: uppercase;
  }
  .quick { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
  .quick a {
    display: flex; align-items: center; gap: 11px;
    padding: 11px 12px; border-radius: 12px; text-decoration: none;
    background: var(--panel); border: 1px solid transparent;
    transition: background .15s ease, border-color .15s ease, transform .15s ease;
  }
  .quick a:hover {
    background: var(--panel-strong); border-color: var(--border);
    transform: translateY(-2px);
  }
  .qmark {
    flex: none; width: 29px; height: 29px; border-radius: 9px;
    display: grid; place-items: center;
    background: rgba(var(--accent-rgb), 0.11);
    border: 1px solid rgba(var(--accent-rgb), 0.22);
    color: var(--accent); font-size: 12px; font-weight: 700;
  }
  .qmeta { display: flex; flex-direction: column; min-width: 0; line-height: 1.3; }
  .qmeta b { font-size: 12.5px; font-weight: 600; color: var(--text); }
  .qmeta small { color: var(--muted); font-size: 10.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  aside { padding-top: 42px; }
  .card {
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 16px; padding: 18px;
  }
  .card-head {
    display: flex; align-items: center; justify-content: space-between;
    color: var(--muted); font-size: 10px; letter-spacing: 2.4px;
    font-weight: 600; margin-bottom: 10px; text-transform: uppercase;
  }
  .card-head .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); }
  .recent-item {
    display: flex; align-items: center; gap: 10px;
    padding: 9px 8px; border-radius: 9px; text-decoration: none;
    transition: background .14s ease;
  }
  .recent-item:hover { background: rgba(255,255,255,0.05); }
  .fav {
    flex: none; width: 24px; height: 24px; border-radius: 7px;
    background: rgba(var(--accent-rgb), 0.09); color: var(--dim);
    display: grid; place-items: center; font-size: 10.5px; font-weight: 700;
  }
  .rmeta { display: flex; flex-direction: column; min-width: 0; flex: 1; line-height: 1.35; }
  .rmeta b { font-size: 12px; font-weight: 500; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .rmeta small { font-size: 10.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .go { color: var(--muted); font-size: 12px; opacity: 0; transition: opacity .14s ease; }
  .recent-item:hover .go { opacity: 1; color: var(--accent); }
  .empty { color: var(--muted); text-align: center; padding: 20px 10px 16px; font-size: 11.5px; }
  .empty .empty-mark { display: block; font-size: 22px; color: rgba(var(--accent-rgb), 0.6); margin-bottom: 8px; }
  .empty b { color: var(--dim); font-size: 12px; font-weight: 600; display: block; margin-bottom: 5px; }
  .empty p { margin: 0; line-height: 1.6; }

  .settings-link {
    width: 100%; margin-top: 12px; cursor: pointer;
    display: flex; align-items: center; justify-content: space-between;
    background: transparent; color: var(--muted); font-family: inherit; font-size: 11.5px;
    border: 1px solid transparent; border-radius: 10px; padding: 11px 13px;
    transition: background .14s ease, color .14s ease;
  }
  .settings-link:hover { background: var(--panel); color: var(--text); }
  .settings-link span { color: #5c6577; font-size: 10.5px; }

  footer {
    position: relative; z-index: 2;
    display: flex; align-items: center; justify-content: space-between; gap: 20px;
    padding: 18px 38px 24px; color: #5b6475; font-size: 10.5px;
  }
  footer .keys { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
  kbd {
    display: inline-block; padding: 1px 5px; border-radius: 4px;
    border: 1px solid rgba(255,255,255,0.10); background: rgba(255,255,255,0.04);
    font-family: inherit; font-size: 10px; color: var(--muted);
  }

  @media (max-width: 860px) {
    main { grid-template-columns: 1fr; gap: 30px; padding-top: 5vh; }
    aside { padding-top: 0; }
    footer .keys { display: none; }
  }
  @keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
  header, main, footer { animation: rise .45s cubic-bezier(.2,.7,.3,1) both; }
  main { animation-delay: .04s; }
</style>
</head>
<body>
  <div class="glow"><span class="orb a"></span><span class="orb b"></span></div>

  <header>
    <div class="brand">
      <span class="mark"><i></i></span>
      <span class="wordmark"><b>CONTEXT</b><span>by batcoif</span></span>
    </div>
    <div class="clock"><div id="time">$CLOCK</div><div id="date">$DATE</div></div>
  </header>

  <main>
    <section class="left">
      <p class="eyebrow">Your web, your context</p>
      <h1 id="greeting">$GREETING.<br><em>Where to?</em></h1>
      <p class="sub">Search the web, or type an address to get moving.</p>

      <form class="search" onsubmit="return doSearch(event)">
        <span class="sicon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
            <circle cx="11" cy="11" r="6.5"></circle><path d="M16.2 16.2 21 21"></path>
          </svg>
        </span>
        <input id="q" autofocus autocomplete="off" spellcheck="false" placeholder="Search or enter address">
        <button type="submit">Go ↗</button>
      </form>
      <div class="hint">No account. No sync. Just the web, with your context.</div>

      <p class="label">Quick links</p>
      <div class="quick">
        $QUICK_LINKS
      </div>
    </section>

    <aside>
      <div class="card">
        <div class="card-head"><span>Jump back in</span><span class="dot"></span></div>
        $RECENT
      </div>
      <button class="settings-link" onclick="ctxSettings()">
        <span>⚙ &nbsp;Context settings</span><span>Ctrl+,</span>
      </button>
    </aside>
  </main>

  <footer>
    <span>Context v$VERSION · by batcoif</span>
    <span class="keys">
      <kbd>Ctrl</kbd>+<kbd>T</kbd> new tab
      <kbd>Ctrl</kbd>+<kbd>L</kbd> address
      <kbd>Ctrl</kbd>+<kbd>,</kbd> settings
    </span>
  </footer>

<script>
  window.__showClock = $SHOW_CLOCK_JS;
  var INTERNAL = 'https://context.start/';

  function ctxOpen(url) {
    if (!url) { return false; }
    window.location.href = INTERNAL + 'open?u=' + encodeURIComponent(url);
    return false;
  }
  function ctxSettings() {
    window.location.href = INTERNAL + 'settings';
    return false;
  }
  function doSearch(event) {
    if (event) { event.preventDefault(); }
    var field = document.getElementById('q');
    var value = field ? field.value.trim() : '';
    if (!value) { return false; }
    window.location.href = INTERNAL + 'search?q=' + encodeURIComponent(value);
    return false;
  }

  function tick() {
    var now = new Date();
    var hh = String(now.getHours()).padStart(2, '0');
    var mm = String(now.getMinutes()).padStart(2, '0');
    var time = document.getElementById('time');
    if (time) { time.textContent = hh + ':' + mm; }
    var date = document.getElementById('date');
    if (date) {
      date.textContent = now.toLocaleDateString(undefined, { weekday: 'short', day: '2-digit', month: 'short' });
    }
    var hour = now.getHours();
    var greeting = hour < 5 ? 'Burning the midnight oil' : hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
    var heading = document.getElementById('greeting');
    if (heading) { heading.firstChild.textContent = greeting + '.'; }
  }

  document.addEventListener('DOMContentLoaded', function () {
    tick();
    setInterval(tick, 1000);
    if (window.__showClock === false) { document.body.classList.add('no-clock'); }
  });
</script>
</body>
</html>"""
    )

    return template.safe_substitute(
        ACCENT=accent,
        ACCENT_TEXT=accent_text_color,
        ACCENT_RGB=accent_rgb,
        QUICK_LINKS=_quick_links_html(),
        RECENT=_recent_html(history),
        SHOW_CLOCK_JS="true" if show_clock else "false",
        CLOCK=clock_text,
        DATE=date_text.upper(),
        GREETING=greeting,
        VERSION=version,
    )
