"""Static configuration for Context."""

VERSION = "0.3"
APP_NAME = "Context"
APP_AUTHOR = "batcoif"
APP_ID = "batcoif.context"
START_URL = "https://context.start/"

# Search engines: display name -> query template.
SEARCH_ENGINES = {
    "DuckDuckGo": "https://duckduckgo.com/?q={q}",
    "Google": "https://www.google.com/search?q={q}",
    "Brave Search": "https://search.brave.com/search?q={q}",
    "Startpage": "https://www.startpage.com/sp/search?query={q}",
    "Bing": "https://www.bing.com/search?q={q}",
    "Ecosia": "https://www.ecosia.org/search?q={q}",
}

# Accent presets for the Appearance settings page.
ACCENTS = [
    ("Mint", "#00e6a8"),
    ("Ember", "#ff5c3d"),
    ("Voltage", "#c6ff3d"),
    ("Magenta", "#ff3d9a"),
    ("Cyan", "#38d9ff"),
    ("Violet", "#a78bfa"),
    ("Gold", "#ffc24b"),
    ("Frost", "#d7dce6"),
]

QUICK_LINKS = [
    ("YouTube", "https://www.youtube.com", "Y"),
    ("GitHub", "https://github.com", "G"),
    ("Reddit", "https://www.reddit.com", "R"),
    ("Wikipedia", "https://www.wikipedia.org", "W"),
    ("Twitch", "https://www.twitch.tv", "T"),
    ("Spotify", "https://open.spotify.com", "S"),
]
