#!/usr/bin/env python3
"""Generate dark & light self-hosted Bento GitHub stats SVGs from the public GitHub API."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import urllib.request
from collections import Counter

USERNAME = os.environ.get("GH_USERNAME", "bayurifkialghifari")
OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "assets"

LANG_COLORS = {
    "PHP": "#4F5D95",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Kotlin": "#A97BFF",
    "Python": "#3572A5",
    "Java": "#b07219",
    "Vue": "#41b883",
    "Rust": "#dea584",
    "Go": "#00ADD8",
    "Astro": "#ff5a03",
    "Shell": "#89e051",
    "PowerShell": "#012456",
    "C": "#555555",
    "C++": "#f34b7d",
    "Dart": "#00B4AB",
    "MQL5": "#4A76B8",
}

EXCLUDED_LANGS = {"HTML", "CSS", "SCSS", "Blade", "Makefile", "Dockerfile"}

THEMES = {
    "dark": {
        "card_bg": "#0d1117",
        "tile_bg": "#161b22",
        "border": "#30363d",
        "tile_border": "#21262d",
        "title": "#e6edf3",
        "muted": "#8b949e",
        "subtle": "#6e7681",
        "bar_bg": "#21262d",
        "blue": "#58a6ff",
        "amber": "#d29922",
        "violet": "#a371f7",
        "green": "#3fb950",
    },
    "light": {
        "card_bg": "#ffffff",
        "tile_bg": "#f6f8fa",
        "border": "#d0d7de",
        "tile_border": "#e6ebf1",
        "title": "#1f2328",
        "muted": "#59636e",
        "subtle": "#6e7781",
        "bar_bg": "#eaeef2",
        "blue": "#0969da",
        "amber": "#9a6700",
        "violet": "#8250df",
        "green": "#1a7f37",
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

    lang_counts: Counter[str] = Counter()
    lang_stars: Counter[str] = Counter()
    for r in owned:
        lang = r.get("language")
        if lang and lang not in EXCLUDED_LANGS:
            lang_counts[lang] += 1
            lang_stars[lang] += int(r.get("stargazers_count", 0))

    ranked_langs = sorted(
        lang_counts.items(),
        key=lambda item: (item[1], lang_stars[item[0]], item[0]),
        reverse=True,
    )[:8]

    created = user.get("created_at", "2019-01-01T00:00:00Z")
    created_year = created[:4]
    updated_str = dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y")

    return {
        "username": username,
        "public_repos": int(user.get("public_repos", len(repos))),
        "followers": int(user.get("followers", 0)),
        "total_stars": int(total_stars),
        "total_forks": int(total_forks),
        "created_year": created_year,
        "updated": updated_str,
        "languages": ranked_langs,
        "lang_total": sum(lang_counts.values()) or 1,
    }


def render_svg(stats: dict, mode: str) -> str:
    t = THEMES[mode]
    top_langs = stats["languages"]
    shown_total = sum(count for _, count in top_langs) or 1
    other_count = max(0, stats["lang_total"] - shown_total)

    bar_x, bar_y, bar_w, bar_h = 26, 62, 378, 12
    bar_segments = []
    cur_x = bar_x
    denom = float(stats["lang_total"])
    for idx, (lang, count) in enumerate(top_langs):
        seg_w = (count / denom) * bar_w
        if idx == len(top_langs) - 1 and other_count == 0:
            seg_w = (bar_x + bar_w) - cur_x
        color = LANG_COLORS.get(lang, t["subtle"])
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w, 1.5):.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w
    if other_count > 0:
        seg_w = (bar_x + bar_w) - cur_x
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w, 1.5):.2f}" height="{bar_h}" fill="{t["subtle"]}" opacity="0.55"/>'
        )

    legend_items = []
    for i, (lang, count) in enumerate(top_langs):
        col = i % 2
        row = i // 2
        lx = 26 + col * 204
        ly = 96 + row * 24
        pct = round((count / denom) * 100)
        color = LANG_COLORS.get(lang, t["subtle"])
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="0" r="4.2" fill="{color}"/>'
            f'<text x="16" y="4" class="sans" font-size="12.5" font-weight="500" fill="{t["title"]}">{html.escape(lang)}</text>'
            f'<text x="174" y="4" text-anchor="end" class="mono" font-size="11.5" fill="{t["muted"]}">{count} · {pct}%</text>'
            f'</g>'
        )

    tiles = [
        ("Public Repos", f'{stats["public_repos"]:,}', t["blue"], 26, 56),
        ("Stars Earned", f'{stats["total_stars"]:,}', t["amber"], 221, 56),
        ("Followers", f'{stats["followers"]:,}', t["violet"], 26, 120),
        ("Total Forks", f'{stats["total_forks"]:,}', t["green"], 221, 120),
    ]
    tile_svg = []
    for label, value, color, tx, ty in tiles:
        tile_svg.append(
            f'<g transform="translate({tx}, {ty})">'
            f'<rect x="0" y="0" width="183" height="54" rx="10" fill="{t["tile_bg"]}" stroke="{t["tile_border"]}" stroke-width="1"/>'
            f'<circle cx="15" cy="18" r="3.5" fill="{color}"/>'
            f'<text x="25" y="21.5" class="sans" font-size="11" font-weight="500" fill="{t["muted"]}">{html.escape(label)}</text>'
            f'<text x="15" y="43" class="mono" font-size="18.5" font-weight="700" fill="{t["title"]}">{html.escape(value)}</text>'
            f'</g>'
        )

    clip_id = f"langBarClip-{mode}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 214" width="880" height="214" role="img" aria-label="GitHub statistics and top languages for {html.escape(stats['username'])}">
  <defs>
    <clipPath id="{clip_id}">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/>
    </clipPath>
    <style>
      .sans {{ font-family: ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, Consolas, "Liberation Mono", monospace; }}
    </style>
  </defs>

  <!-- Left card: GitHub Snapshot -->
  <g transform="translate(0, 0)">
    <rect x="0.5" y="0.5" width="429" height="213" rx="14" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="26" y="34" class="sans" font-size="14" font-weight="600" fill="{t['title']}">GitHub Snapshot</text>
    <text x="404" y="34" text-anchor="end" class="mono" font-size="10.5" fill="{t['subtle']}">since {html.escape(stats['created_year'])}</text>
    {''.join(tile_svg)}
    <text x="26" y="195" class="mono" font-size="10.5" fill="{t['subtle']}">github.com/{html.escape(stats['username'])}</text>
    <text x="404" y="195" text-anchor="end" class="mono" font-size="10.5" fill="{t['subtle']}">updated {html.escape(stats['updated'])}</text>
  </g>

  <!-- Right card: Languages -->
  <g transform="translate(450, 0)">
    <rect x="0.5" y="0.5" width="429" height="213" rx="14" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
    <text x="26" y="34" class="sans" font-size="14" font-weight="600" fill="{t['title']}">Top Languages</text>
    <text x="404" y="34" text-anchor="end" class="mono" font-size="10.5" fill="{t['subtle']}">{stats['lang_total']} non-fork repos</text>

    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{t['bar_bg']}"/>
    <g clip-path="url(#{clip_id})">
      {''.join(bar_segments)}
    </g>

    {''.join(legend_items)}
    <text x="26" y="195" class="mono" font-size="10.5" fill="{t['subtle']}">primary repo language (excl. HTML/CSS/Blade)</text>
  </g>
</svg>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = collect_stats(USERNAME)
    for mode in ("dark", "light"):
        out_path = OUT_DIR / f"stats-{mode}.svg"
        out_path.write_text(render_svg(stats, mode), encoding="utf-8", newline="\n")
        print(f"Wrote {out_path}")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
