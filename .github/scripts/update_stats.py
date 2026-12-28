#!/usr/bin/env python3
"""Generate compact dark & light GitHub Snapshot SVGs (no Top Languages)."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "bayurifkialghifari")
OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "assets"

THEMES = {
    "dark": {
        "card_bg": "#0d1117",
        "tile_bg": "#161b22",
        "border": "#30363d",
        "title": "#e6edf3",
        "muted": "#8b949e",
        "subtle": "#6e7681",
    },
    "light": {
        "card_bg": "#ffffff",
        "tile_bg": "#f6f8fa",
        "border": "#d0d7de",
        "title": "#1f2328",
        "muted": "#59636e",
        "subtle": "#6e7781",
    },
}


def fetch_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-readme-stats",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_stats(username: str) -> dict:
    user = fetch_json(f"https://api.github.com/users/{username}")
    repos = []
    page = 1
    while True:
        chunk = fetch_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&page={page}&type=owner"
        )
        if not chunk:
            break
        repos.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1

    owned = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in owned)
    total_forks = sum(r.get("forks_count", 0) for r in owned)

    created = user.get("created_at", "2019-01-01T00:00:00Z")
    updated_str = dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y")

    return {
        "username": username,
        "public_repos": int(user.get("public_repos", len(repos))),
        "followers": int(user.get("followers", 0)),
        "total_stars": int(total_stars),
        "total_forks": int(total_forks),
        "created_year": created[:4],
        "updated": updated_str,
    }


def render_svg(stats: dict, mode: str) -> str:
    t = THEMES[mode]
    items = [
        ("Public Repos", f'{stats["public_repos"]:,}'),
        ("Stars Earned", f'{stats["total_stars"]:,}'),
        ("Followers", f'{stats["followers"]:,}'),
        ("Total Forks", f'{stats["total_forks"]:,}'),
    ]

    tile_w = 208
    gap = 16
    tiles = []
    for idx, (label, value) in enumerate(items):
        x = idx * (tile_w + gap)
        tiles.append(
            f'<g transform="translate({x}, 0)">'
            f'<rect x="0.5" y="0.5" width="{tile_w - 1}" height="68" rx="8" fill="{t["tile_bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="16" y="25" class="sans" font-size="11.5" font-weight="500" fill="{t["muted"]}">{html.escape(label)}</text>'
            f'<text x="16" y="51" class="mono" font-size="21" font-weight="700" fill="{t["title"]}">{html.escape(value)}</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 96" width="880" height="96" role="img" aria-label="GitHub snapshot for {html.escape(stats['username'])}">
  <style>
    .sans {{ font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, "Liberation Mono", monospace; }}
  </style>
  {''.join(tiles)}
  <text x="2" y="88" class="mono" font-size="10.5" fill="{t['subtle']}">github.com/{html.escape(stats['username'])} · since {html.escape(stats['created_year'])}</text>
  <text x="878" y="88" text-anchor="end" class="mono" font-size="10.5" fill="{t['subtle']}">updated {html.escape(stats['updated'])}</text>
</svg>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = collect_stats(USERNAME)
    for mode in ("dark", "light"):
        out_path = OUT_DIR / f"snapshot-{mode}.svg"
        out_path.write_text(render_svg(stats, mode), encoding="utf-8", newline="\n")
        print(f"Wrote {out_path}")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
