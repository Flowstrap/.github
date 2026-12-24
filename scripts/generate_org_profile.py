#!/usr/bin/env python3
"""
Flowstrap GitHub Organization Profile README generator.

- Pulls live organization metrics, public repositories, latest releases/tags,
  and aggregated language bytes directly from the GitHub REST API.
- Zero third-party Python dependencies (standard library only).
- Follows Flowstrap Material 3 Expressive (M3E) + Monet (#00AEC9) rules:
  pure solid tonal layers, no gradients, no glow, no decorative 1px borders,
  authentic Flowstrap emblem geometry & dark/light color polarity.
"""

import argparse
import json
import math
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROFILE_DIR = os.path.join(ROOT, "profile")
ASSETS_DIR = os.path.join(PROFILE_DIR, "assets")
README_PATH = os.path.join(PROFILE_DIR, "README.md")

FONT_SANS = "'Inter', 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# Flowstrap Monet HCT Tonal Palette derived from #00AEC9
THEMES = {
    "dark": {
        "card": "#151C1E",
        "surface": "#1E2629",
        "surface2": "#283236",
        "surface3": "#323D42",
        "on_bg": "#E0E3E5",
        "on_var": "#BEC8CB",
        "muted": "#889296",
        "primary": "#5CD5EE",
        "on_primary": "#003640",
        "primary_c": "#004E5D",
        "on_primary_c": "#B5EBFF",
        "secondary": "#B2CBD2",
        "secondary_c": "#2E464D",
        "on_secondary_c": "#CEE7EE",
        "tertiary": "#C1C3EB",
        "tertiary_c": "#3D4163",
        "on_tertiary_c": "#E0E0FF",
        "logo_outer": "#003640",
        "logo_inner": "#004957",
        "logo_up": "#5CD5EE",
        "logo_up_crest": "#32C1DF",
        "logo_lo": "#B5EBFF",
        "logo_lo_crest": "#8CE2FA",
        "wave1": "#003A46",
        "wave2": "#005363",
        "wave3": "#32B8D6",
        "langs": {
            "Rust": "#E6A377",
            "Kotlin": "#C1C3EB",
            "JavaScript": "#E5D06B",
            "TypeScript": "#63B3ED",
            "CSS": "#5CD5EE",
            "HTML": "#ED9B8A",
            "Python": "#7CB7E8",
            "Other": "#8FA6AD",
        },
    },
    "light": {
        "card": "#EEF6F8",
        "surface": "#E2EEF2",
        "surface2": "#D4E6EC",
        "surface3": "#C6DDE5",
        "on_bg": "#151D1F",
        "on_var": "#3E494C",
        "muted": "#627074",
        "primary": "#00687B",
        "on_primary": "#FFFFFF",
        "primary_c": "#B5EBFF",
        "on_primary_c": "#001F26",
        "secondary": "#4A6268",
        "secondary_c": "#CCE6EE",
        "on_secondary_c": "#072026",
        "tertiary": "#565B82",
        "tertiary_c": "#DFE0FF",
        "on_tertiary_c": "#151A3D",
        "logo_outer": "#B5EBFF",
        "logo_inner": "#D9F5FF",
        "logo_up": "#00687B",
        "logo_up_crest": "#0089A3",
        "logo_lo": "#009CB8",
        "logo_lo_crest": "#2FC0DE",
        "wave1": "#CCEBF4",
        "wave2": "#8CD8EB",
        "wave3": "#008BA6",
        "langs": {
            "Rust": "#B8622E",
            "Kotlin": "#585AA0",
            "JavaScript": "#9E7A0E",
            "TypeScript": "#2B6CB0",
            "CSS": "#007388",
            "HTML": "#BA4D3E",
            "Python": "#2F6F9F",
            "Other": "#5A7279",
        },
    },
}

# Authentic Flowstrap brand geometry from public/brand/flowstrap-{dark,light}.svg
FLOW_BAND = (
    "M -140 -8 L -140 -106 A 34 34 0 0 1 -106 -140 L 106 -140 "
    "A 34 34 0 0 1 140 -106 L 140 -38 Q 140 -26 128 -26 "
    "C 92 -26 86 12 56 12 Q 45 12 45 0 L 45 -35 A 10 10 0 0 0 35 -45 "
    "L -35 -45 A 10 10 0 0 0 -45 -35 Q -45 -34 -56 -34 "
    "C -86 -34 -92 4 -128 4 Q -140 4 -140 -8 Z"
)
FLOW_CREST = (
    "M -148 -68 C -104 -68 -86 -108 -34 -108 "
    "C 26 -108 62 -76 148 -78 L 148 -148 L -148 -148 Z"
)

# Clean geometric vector icons (24x24 viewBox)
ICONS = {
    "desktop": '<rect x="2" y="3" width="20" height="14" rx="2.5"/><path d="M8 21h8M12 17v4"/>',
    "phone": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "repo": '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>',
    "tag": '<path d="M12 2H2v10l9.29 9.29a1 1 0 0 0 1.42 0l7.58-7.58a1 1 0 0 0 0-1.42L12 2Z"/><circle cx="7.5" cy="7.5" r="1.3" fill="currentColor" stroke="none"/>',
    "dashboard": '<rect width="7" height="9" x="3" y="3" rx="1.5"/><rect width="7" height="5" x="14" y="3" rx="1.5"/><rect width="7" height="9" x="14" y="12" rx="1.5"/><rect width="7" height="5" x="3" y="16" rx="1.5"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "sparkles": '<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.14-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.14a.5.5 0 0 1 .96 0l1.58 6.14a2 2 0 0 0 1.44 1.44l6.14 1.58a.5.5 0 0 1 0 .96l-6.14 1.58a2 2 0 0 0-1.44 1.44l-1.58 6.14a.5.5 0 0 1-.96 0z"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 11.2a3.5 3.5 0 1 0 0-6.4M21.5 20a6.5 6.5 0 0 0-4-6"/>',
    "puzzle": '<path d="M19.44 7.85c-.05.32.06.65.29.88l1.57 1.57c.47.47.7 1.09.7 1.7s-.23 1.23-.7 1.7l-1.61 1.61a.98.98 0 0 1-.84.28c-.47-.07-.8-.48-.97-.93a2.5 2.5 0 1 0-3.21 3.21c.45.17.85.5.93.97a.98.98 0 0 1-.28.84l-1.61 1.61c-.47.47-1.09.71-1.7.71s-1.23-.24-1.7-.71l-1.57-1.57a1.03 1.03 0 0 0-.88-.29c-.49.07-.84.5-1.02.97a2.5 2.5 0 1 1-3.24-3.24c.46-.18.89-.53.97-1.02a1.03 1.03 0 0 0-.29-.88L2.7 13.7A2.4 2.4 0 0 1 2 12c0-.62.24-1.23.7-1.7l1.53-1.53c.24-.24.58-.35.92-.3.52.08.88.53 1.07 1.01a2.5 2.5 0 1 0 3.26-3.26c-.48-.2-.93-.56-1.01-1.07-.05-.34.06-.68.3-.92L10.3 2.7A2.4 2.4 0 0 1 12 2c.62 0 1.23.24 1.7.7l1.57 1.57c.23.23.56.34.88.29.49-.07.84-.5 1.02-.97a2.5 2.5 0 1 1 3.24 3.24c-.46.18-.89.53-.97 1.02Z"/>',
    "palette": '<circle cx="13.5" cy="6.5" r=".7" fill="currentColor" stroke="none"/><circle cx="17.5" cy="10.5" r=".7" fill="currentColor" stroke="none"/><circle cx="8.5" cy="7.5" r=".7" fill="currentColor" stroke="none"/><circle cx="6.5" cy="12.5" r=".7" fill="currentColor" stroke="none"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.12-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.56-2.5 5.56-5.55C21.97 6.01 17.46 2 12 2z"/>',
    "overlay": '<rect x="3" y="4" width="18" height="16" rx="4"/><path d="M8 9h8M9 15h.01M15 15h.01M12 15h.01"/>',
}

# Optional localized presentation hints for flagship repos; all stats, versions,
# languages, and newly added repos are discovered automatically from GitHub API.
KNOWN_REPO_META = {
    "Flowstrap": {
        "order": 0,
        "badge": "Windows 10 / 11",
        "icon": "desktop",
        "tone": "primary",
        "link_label": "Windows 桌面端",
        "desc": (
            "基于 Tauri 2 与 Rust 打造的桌面端启动器，",
            "支持多账号、Mods、FastFlags、叠加层与即时回放。",
        ),
    },
    "Flowstrap-Mobile": {
        "order": 1,
        "badge": "Android 7.0+",
        "icon": "phone",
        "tone": "tertiary",
        "link_label": "Android 移动端",
        "desc": (
            "使用 Jetpack Compose 打造的移动端启动器，",
            "支持双服切换、悬浮叠加层、Root Mods 与好友监测。",
        ),
    },
}

# Used ONLY when --offline is explicitly passed for local preview without network.
OFFLINE_SAMPLE = {
    "org": "Flowstrap",
    "org_name": "Flowstrap",
    "blog": "",
    "repos_count": 2,
    "stars": 0,
    "forks": 0,
    "license": "GPL-3.0",
    "latest_release": "v0.1.8-alpha",
    "latest_release_repo": "Flowstrap",
    "updated_at": "Offline Preview",
    "langs": [
        ("Rust", 955404),
        ("Kotlin", 847191),
        ("JavaScript", 587734),
        ("CSS", 222831),
        ("HTML", 135304),
    ],
    "repos": [
        {
            "name": "Flowstrap",
            "html_url": "https://github.com/Flowstrap/Flowstrap",
            "description": "A modern Roblox bootstrapper and companion for Windows, built with Tauri and Material 3 Expressive.",
            "language": "Rust",
            "stars": 0,
            "forks": 0,
            "license": "GPL-3.0",
            "release": "v0.1.8-alpha",
        },
        {
            "name": "Flowstrap-Mobile",
            "html_url": "https://github.com/Flowstrap/Flowstrap-Mobile",
            "description": "A modern Roblox launcher and companion for Android, built with Jetpack Compose and Material 3 Expressive.",
            "language": "Kotlin",
            "stars": 0,
            "forks": 0,
            "license": "GPL-3.0",
            "release": "开发中",
        },
    ],
}


def esc(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def http_json(url, token):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Flowstrap-Org-Profile-Generator/1.0",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_latest_tag(org, repo_name, token):
    try:
        releases = http_json(f"https://api.github.com/repos/{org}/{repo_name}/releases?per_page=5", token)
        for rel in releases:
            if not rel.get("draft") and rel.get("tag_name"):
                return rel["tag_name"], rel.get("published_at") or rel.get("created_at") or ""
    except Exception:
        pass
    try:
        tags = http_json(f"https://api.github.com/repos/{org}/{repo_name}/tags?per_page=1", token)
        if tags and tags[0].get("name"):
            return tags[0]["name"], ""
    except Exception:
        pass
    return "开发中", ""


def fetch_live_org_data(org, token):
    org_info = http_json(f"https://api.github.com/orgs/{org}", token)
    raw_repos = http_json(f"https://api.github.com/orgs/{org}/repos?per_page=100&type=public&sort=pushed", token)

    public_repos = [
        r for r in raw_repos
        if not r.get("archived") and not r.get("disabled") and r.get("name") != ".github"
    ]

    lang_totals = {}
    license_counts = {}
    repo_entries = []
    latest_overall = ("", "", "")  # (published_at, tag, repo_name)

    for r in public_repos:
        name = r["name"]
        stars = int(r.get("stargazers_count", 0))
        forks = int(r.get("forks_count", 0))
        spdx = (r.get("license") or {}).get("spdx_id") or ""
        if spdx and spdx != "NOASSERTION":
            license_counts[spdx] = license_counts.get(spdx, 0) + 1

        try:
            langs = http_json(r["languages_url"], token)
            for lang_name, byte_count in langs.items():
                lang_totals[lang_name] = lang_totals.get(lang_name, 0) + int(byte_count)
        except Exception:
            if r.get("language"):
                lang_totals[r["language"]] = lang_totals.get(r["language"], 0) + max(int(r.get("size", 1)), 1)

        tag, published_at = fetch_latest_tag(org, name, token)
        if tag != "开发中" and (published_at > latest_overall[0] or (not latest_overall[1])):
            latest_overall = (published_at, tag, name)

        repo_entries.append({
            "name": name,
            "html_url": r.get("html_url") or f"https://github.com/{org}/{name}",
            "description": (r.get("description") or "").strip(),
            "language": r.get("language") or "Code",
            "stars": stars,
            "forks": forks,
            "license": spdx if spdx and spdx != "NOASSERTION" else "Open Source",
            "release": tag,
        })

    # Keep flagship repos first, then sort additional repos by stars & name
    repo_entries.sort(
        key=lambda item: (
            KNOWN_REPO_META.get(item["name"], {}).get("order", 99),
            -item["stars"],
            item["name"].lower(),
        )
    )

    ordered_langs = sorted(lang_totals.items(), key=lambda kv: -kv[1])
    langs_top = ordered_langs[:5]
    other_bytes = sum(v for _, v in ordered_langs[5:])
    if other_bytes > 0:
        langs_top.append(("Other", other_bytes))

    primary_license = max(license_counts.items(), key=lambda kv: kv[1])[0] if license_counts else "GPL-3.0"
    desktop_repo = next((r for r in repo_entries if r["name"] == "Flowstrap"), None)
    headline_tag = (
        desktop_repo["release"]
        if desktop_repo and desktop_repo["release"] != "开发中"
        else (latest_overall[1] or "开发中")
    )
    headline_repo = (
        "Flowstrap"
        if desktop_repo and desktop_repo["release"] != "开发中"
        else (latest_overall[2] or org)
    )

    blog = (org_info.get("blog") or "").strip()
    if blog and not blog.startswith(("http://", "https://")):
        blog = "https://" + blog

    return {
        "org": org,
        "org_name": (org_info.get("name") or org).strip(),
        "blog": blog,
        "repos_count": len(repo_entries),
        "stars": sum(r["stars"] for r in repo_entries),
        "forks": sum(r["forks"] for r in repo_entries),
        "license": primary_license,
        "latest_release": headline_tag,
        "latest_release_repo": headline_repo,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d UTC"),
        "langs": langs_top or [("Rust", 1)],
        "repos": repo_entries,
    }


def wrap_two_lines(text, max_units=25):
    if not text:
        return ("开源项目仓库，欢迎访问查看详情。", "")
    line1, line2 = [], []
    units = 0.0
    on_first = True
    for ch in text:
        u = 1.0 if ord(ch) > 127 else 0.56
        if on_first:
            if units + u > max_units:
                on_first = False
                units = u
                line2.append(ch)
            else:
                units += u
                line1.append(ch)
        else:
            if units + u > max_units - 1.2:
                line2.append("…")
                break
            units += u
            line2.append(ch)
    return ("".join(line1).strip(), "".join(line2).strip())


def icon_svg(name, x, y, size, color):
    scale = size / 24.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({scale:.4f})" '
        f'fill="none" stroke="{color}" stroke-width="2.1" '
        f'stroke-linecap="round" stroke-linejoin="round" color="{color}">'
        f'{ICONS[name]}</g>'
    )


def scalloped(cx, cy, lobes, r_outer, r_inner, rot_deg=0.0):
    steps = lobes * 18
    rot = math.radians(rot_deg)
    pts = []
    for i in range(steps):
        a = (i / steps) * math.tau
        r = (r_outer + r_inner) / 2 + ((r_outer - r_inner) / 2) * math.cos(lobes * a)
        pts.append(f"{'M' if i == 0 else 'L'}{cx + math.cos(a + rot) * r:.1f} {cy + math.sin(a + rot) * r:.1f}")
    return " ".join(pts) + " Z"


def clover_path(cx, cy, r):
    return scalloped(cx, cy, 4, r, r * 0.72, 45.0)


def arch_path(cx, cy, r):
    w = r * 1.72
    h = r * 1.80
    x0 = cx - w / 2
    y0 = cy - h / 2
    x1 = cx + w / 2
    y1 = cy + h / 2
    br = r * 0.34
    ar = w / 2
    return (
        f"M {x0:.1f} {y0 + ar:.1f} "
        f"A {ar:.1f} {ar:.1f} 0 0 1 {x1:.1f} {y0 + ar:.1f} "
        f"L {x1:.1f} {y1 - br:.1f} "
        f"A {br:.1f} {br:.1f} 0 0 1 {x1 - br:.1f} {y1:.1f} "
        f"L {x0 + br:.1f} {y1:.1f} "
        f"A {br:.1f} {br:.1f} 0 0 1 {x0:.1f} {y1 - br:.1f} Z"
    )


def flowstrap_emblem(c, cx, cy, scale, uid):
    return f"""
  <defs>
    <path id="fb-{uid}" d="{FLOW_BAND}"/>
    <clipPath id="uc-{uid}"><use href="#fb-{uid}"/></clipPath>
    <clipPath id="lc-{uid}"><use href="#fb-{uid}" transform="rotate(180)"/></clipPath>
    <path id="fc-{uid}" d="{FLOW_CREST}"/>
  </defs>
  <g transform="translate({cx} {cy}) scale({scale:.4f})">
    <g transform="rotate(14)" fill="{c['logo_outer']}">
      <rect x="-198" y="-198" width="396" height="396" rx="108"/>
      <rect x="-198" y="-198" width="396" height="396" rx="108" transform="rotate(45)"/>
    </g>
    <g transform="rotate(14)" fill="{c['logo_inner']}">
      <rect x="-166" y="-166" width="332" height="332" rx="90"/>
      <rect x="-166" y="-166" width="332" height="332" rx="90" transform="rotate(45)"/>
    </g>
    <g transform="rotate(14) scale(0.96)">
      <g clip-path="url(#uc-{uid})">
        <rect x="-150" y="-150" width="300" height="300" fill="{c['logo_up']}"/>
        <use href="#fc-{uid}" fill="{c['logo_up_crest']}"/>
      </g>
      <g clip-path="url(#lc-{uid})">
        <rect x="-150" y="-150" width="300" height="300" fill="{c['logo_lo']}"/>
        <use href="#fc-{uid}" transform="rotate(180)" fill="{c['logo_lo_crest']}"/>
      </g>
    </g>
  </g>"""


def render_hero(c, data, mode):
    taglines = [
        "Material 3 Expressive 风格的 Roblox 启动器",
        "桌面端与 Android 移动端双端开源项目",
        "莫奈动态配色 · Mods 管理 · 游戏内叠加层",
    ]
    chips = [
        ("desktop", "Windows · Tauri 2", c["primary_c"], c["on_primary_c"], c["primary"]),
        ("phone", "Android · Compose", c["tertiary_c"], c["on_tertiary_c"], c["tertiary"]),
        ("shield", f"{data['license']} 开源", c["secondary_c"], c["on_secondary_c"], c["secondary"]),
    ]

    chip_parts = []
    x = 278
    for idx, (ico, text, bg, fg, ic_col) in enumerate(chips):
        text_w = sum(14.0 if ord(ch) > 127 else 7.8 for ch in text)
        w = int(round(14 + 17 + 8 + text_w + 15))
        chip_parts.append(
            f'<g class="chip c{idx+1}">'
            f'<rect x="{x}" y="204" width="{w}" height="40" rx="20" fill="{bg}"/>'
            f'{icon_svg(ico, x + 13, 215.5, 17, ic_col)}'
            f'<text x="{x + 37}" y="229" font-family="{FONT_SANS}" font-size="13.5" font-weight="650" fill="{fg}">{esc(text)}</text>'
            f'</g>'
        )
        x += w + 10

    tag_parts = [
        f'<text class="tag t{i+1}" x="278" y="164" font-family="{FONT_SANS}" font-size="19.5" font-weight="500" fill="{c["on_var"]}">{esc(t)}</text>'
        for i, t in enumerate(taglines)
    ]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="300" viewBox="0 0 840 300" fill="none">
<style>
  .title{{opacity:0;transform:translateY(14px);animation:up .75s cubic-bezier(.38,1.21,.22,1) .04s both}}
  .chip{{opacity:0;transform:translateY(10px);animation:up .7s cubic-bezier(.38,1.21,.22,1) both}}
  .c1{{animation-delay:.24s}}.c2{{animation-delay:.34s}}.c3{{animation-delay:.44s}}
  .tag{{opacity:0;animation:cycle 12s linear infinite}}
  .t1{{animation-delay:0s}}.t2{{animation-delay:-4s}}.t3{{animation-delay:-8s}}
  .b1{{animation:spin 56s linear infinite;transform-box:fill-box;transform-origin:center}}
  .b2{{animation:bob 9s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
  .b3{{animation:drift 13s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}}
  @keyframes up{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
  @keyframes cycle{{0%{{opacity:0;transform:translateY(5px)}}5%{{opacity:1;transform:none}}28%{{opacity:1;transform:none}}33%{{opacity:0;transform:translateY(-5px)}}100%{{opacity:0}}}}
  @keyframes spin{{to{{transform:rotate(360deg)}}}}
  @keyframes bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-8px)}}}}
  @keyframes drift{{from{{transform:translate(0,0)}}to{{transform:translate(-10px,6px)}}}}
  @media (prefers-reduced-motion:reduce){{
    .title,.chip,.b1,.b2,.b3{{animation:none;opacity:1;transform:none}}
    .tag{{animation:none;opacity:0}}.t1{{opacity:1}}
  }}
</style>
<clipPath id="hero-clip-{mode}"><rect width="840" height="300" rx="30"/></clipPath>
<g clip-path="url(#hero-clip-{mode})">
  <rect width="840" height="300" rx="30" fill="{c['card']}"/>
  <path class="b1" d="{scalloped(802, 32, 8, 132, 110, 15)}" fill="{c['primary_c']}" opacity="0.56"/>
  <path class="b2" d="{clover_path(818, 280, 88)}" fill="{c['tertiary_c']}" opacity="0.52"/>
  <path class="b3" d="{scalloped(686, 298, 7, 48, 38, 0)}" fill="{c['secondary_c']}" opacity="0.62"/>
  {flowstrap_emblem(c, 146, 150, 0.415, f'hero-{mode}')}
  <text class="title" x="278" y="122" font-family="{FONT_SANS}" font-size="58" font-weight="800" letter-spacing="-1.6" fill="{c['on_bg']}">{esc(data['org_name'])}</text>
  {''.join(tag_parts)}
  {''.join(chip_parts)}
</g>
</svg>"""


def render_overview(c, data, mode):
    W, H = 840, 326
    stars_val = f"{data['stars']:,}"
    forks_sub = f"{data['forks']:,} Forks" if data["forks"] > 0 else "持续更新"
    release_label = "最新版本"
    release_sub = data["latest_release_repo"][:14]
    metrics = [
        ("repo", str(data["repos_count"]), "公开仓库", "Windows · Android", c["primary_c"], c["on_primary_c"], c["surface"], c["primary"]),
        ("star", stars_val, "组织 Star", forks_sub, c["surface"], c["on_bg"], c["primary_c"], c["primary"]),
        ("tag", data["latest_release"], release_label, release_sub, c["surface"], c["on_bg"], c["secondary_c"], c["secondary"]),
        ("shield", data["license"], "开源协议", "自由透明共建", c["tertiary_c"], c["on_tertiary_c"], c["surface"], c["tertiary"]),
    ]

    tile_parts = []
    for i, (ico, val, label, sub, tile_bg, title_fg, ico_bg, ico_fg) in enumerate(metrics):
        tx = 28 + (i % 2) * 208
        ty = 94 + (i // 2) * 106
        fs = 26 if len(val) <= 7 else (18.5 if len(val) <= 13 else 15.5)
        val_y = ty + (39 if len(val) <= 7 else 37)
        sub_fg = title_fg if tile_bg != c["surface"] else c["muted"]
        sub_op = "0.78" if tile_bg != c["surface"] else "1"
        tile_parts.append(
            f'<g class="tile t{i+1}">'
            f'<rect x="{tx}" y="{ty}" width="196" height="94" rx="24" fill="{tile_bg}"/>'
            f'<rect x="{tx + 14}" y="{ty + 14}" width="34" height="34" rx="12" fill="{ico_bg}"/>'
            f'{icon_svg(ico, tx + 22, ty + 22, 18, ico_fg)}'
            f'<text x="{tx + 58}" y="{val_y}" font-family="{FONT_SANS}" font-size="{fs}" font-weight="800" fill="{title_fg}">{esc(val)}</text>'
            f'<text x="{tx + 16}" y="{ty + 72}" font-family="{FONT_SANS}" font-size="12.5" font-weight="650" fill="{title_fg}" opacity="0.9">{esc(label)}</text>'
            f'<text x="{tx + 180}" y="{ty + 72}" font-family="{FONT_SANS}" font-size="11.5" fill="{sub_fg}" opacity="{sub_op}" text-anchor="end">{esc(sub)}</text>'
            f'</g>'
        )

    langs = data["langs"][:6]
    total = sum(v for _, v in langs) or 1
    bar_x, bar_y, bar_w = 478, 150, 312
    cur_x = float(bar_x)
    bar_parts = []
    legend_parts = []
    for i, (name, val) in enumerate(langs):
        seg_w = bar_w * val / total
        col = c["langs"].get(name, c["langs"]["Other"])
        draw_w = max(seg_w - 4, 6)
        bar_parts.append(
            f'<g class="bar" style="animation-delay:{0.25 + i * 0.08:.2f}s">'
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{draw_w:.1f}" height="14" rx="7" fill="{col}"/>'
            f'</g>'
        )
        cur_x += seg_w

        pct = val * 100.0 / total
        col_i = i % 2
        row_i = i // 2
        lx = 478 + col_i * 164
        ly = 192 + row_i * 25
        legend_parts.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{col}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{c["on_bg"]}">{esc(name)}</text>'
            f'<text x="{lx + 144}" y="{ly}" font-family="{FONT_MONO}" font-size="12" fill="{c["muted"]}" text-anchor="end">{pct:.1f}%</text>'
        )

    stack_pills = [("Tauri 2", 68), ("Jetpack Compose", 118), ("M3E Monet", 86)]
    sx = 478
    stack_parts = []
    for label, pw in stack_pills:
        stack_parts.append(
            f'<rect x="{sx}" y="256" width="{pw}" height="24" rx="12" fill="{c["surface2"]}"/>'
            f'<text x="{sx + pw / 2:.1f}" y="272" font-family="{FONT_SANS}" font-size="11.5" font-weight="600" fill="{c["on_var"]}" text-anchor="middle">{esc(label)}</text>'
        )
        sx += pw + 8

    stamp = f"自动同步 · {data['updated_at']}"
    stamp_w = int(round(sum(12.5 if ord(ch) > 127 else 7.4 for ch in stamp) + 26))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
<style>
  .tile{{opacity:0;transform:translateY(10px);animation:up .7s cubic-bezier(.38,1.21,.22,1) both}}
  .t1{{animation-delay:.06s}}.t2{{animation-delay:.14s}}.t3{{animation-delay:.22s}}.t4{{animation-delay:.30s}}
  .bar{{transform:scaleX(0);transform-box:fill-box;transform-origin:left center;animation:grow .85s cubic-bezier(.2,0,0,1) both}}
  @keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
  @keyframes grow{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
  @media (prefers-reduced-motion:reduce){{.tile,.bar{{animation:none;opacity:1;transform:none}}}}
</style>
<rect width="{W}" height="{H}" rx="30" fill="{c['card']}"/>
<path d="{scalloped(50, 50, 8, 22, 18.5, 14)}" fill="{c['primary_c']}"/>
{icon_svg("dashboard", 40, 40, 20, c["primary"])}
<text x="86" y="57" font-family="{FONT_SANS}" font-size="22" font-weight="750" fill="{c['on_bg']}">组织概览</text>
<rect x="{812 - stamp_w}" y="34" width="{stamp_w}" height="32" rx="16" fill="{c['surface']}"/>
<text x="{812 - stamp_w / 2:.1f}" y="54.5" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{c['muted']}" text-anchor="middle">{esc(stamp)}</text>
{''.join(tile_parts)}
<rect x="456" y="94" width="356" height="200" rx="24" fill="{c['surface']}"/>
<text x="478" y="124" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="{c['on_bg']}">技术栈与语言分布</text>
<text x="478" y="140" font-family="{FONT_SANS}" font-size="12" fill="{c['muted']}">实时汇总组织下公开仓库源码占比</text>
{''.join(bar_parts)}
{''.join(legend_parts)}
{''.join(stack_parts)}
</svg>"""


def render_projects(c, data, mode):
    repos = data["repos"][:6]
    rows = max(1, (len(repos) + 1) // 2)
    W = 840
    H = 94 + rows * 184 + 16

    card_parts = []
    for idx, repo in enumerate(repos):
        meta = KNOWN_REPO_META.get(repo["name"], {})
        col_idx = idx % 2
        row_idx = idx // 2
        x = 28 + col_idx * 400
        y = 94 + row_idx * 184

        tone = meta.get("tone", "secondary")
        badge_bg = c[f"{tone}_c"]
        badge_fg = c[f"on_{tone}_c"]
        ico_fg = c[tone]
        ico_name = meta.get("icon", "code")
        badge_text = meta.get("badge") or repo["language"] or "Repo"

        desc1, desc2 = meta.get("desc") or wrap_two_lines(repo["description"], 24)
        lang_label = repo["language"] or "Code"
        lang_col = c["langs"].get(lang_label, c["langs"]["Other"])
        tag_text = repo["release"]
        stars_text = f"{repo['stars']:,} Stars"

        bw = int(round(sum(12 if ord(ch) > 127 else 7.6 for ch in badge_text) + 22))
        tw = int(round(sum(12 if ord(ch) > 127 else 7.4 for ch in tag_text) + 20))
        name_display = repo["name"] if len(repo["name"]) <= 18 else repo["name"][:17] + "…"

        card_parts.append(f"""
  <g class="pr" style="animation-delay:{0.08 + idx * 0.1:.2f}s">
    <rect x="{x}" y="{y}" width="384" height="172" rx="24" fill="{c['surface']}"/>
    <rect x="{x + 16}" y="{y + 18}" width="38" height="38" rx="13" fill="{badge_bg}"/>
    {icon_svg(ico_name, x + 25.5, y + 27.5, 19, ico_fg)}
    <text x="{x + 64}" y="{y + 43}" font-family="{FONT_SANS}" font-size="19.5" font-weight="750" fill="{c['on_bg']}">{esc(name_display)}</text>
    <rect x="{x + 366 - bw}" y="{y + 24}" width="{bw}" height="28" rx="14" fill="{badge_bg}"/>
    <text x="{x + 366 - bw / 2:.1f}" y="{y + 42.5}" font-family="{FONT_SANS}" font-size="12" font-weight="700" fill="{badge_fg}" text-anchor="middle">{esc(badge_text)}</text>
    <text x="{x + 20}" y="{y + 84}" font-family="{FONT_SANS}" font-size="14" fill="{c['on_var']}">{esc(desc1)}</text>
    <text x="{x + 20}" y="{y + 107}" font-family="{FONT_SANS}" font-size="14" fill="{c['on_var']}">{esc(desc2)}</text>
    <circle cx="{x + 25}" cy="{y + 146}" r="5" fill="{lang_col}"/>
    <text x="{x + 37}" y="{y + 150.5}" font-family="{FONT_SANS}" font-size="13" font-weight="600" fill="{c['on_var']}">{esc(lang_label)}</text>
    <rect x="{x + 126}" y="{y + 132}" width="{tw}" height="26" rx="13" fill="{c['surface2']}"/>
    <text x="{x + 126 + tw / 2:.1f}" y="{y + 149}" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{c['on_var']}" text-anchor="middle">{esc(tag_text)}</text>
    <text x="{x + 364}" y="{y + 150.5}" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{c['muted']}" text-anchor="end">{esc(stars_text)}</text>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
<style>
  .pr{{opacity:0;transform:translateY(12px);animation:up .75s cubic-bezier(.38,1.21,.22,1) both}}
  @keyframes up{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}
  @media (prefers-reduced-motion:reduce){{.pr{{animation:none;opacity:1;transform:none}}}}
</style>
<rect width="{W}" height="{H}" rx="30" fill="{c['card']}"/>
<path d="{scalloped(50, 50, 8, 22, 18.5, 14)}" fill="{c['secondary_c']}"/>
{icon_svg("layers", 40, 40, 20, c["secondary"])}
<text x="86" y="57" font-family="{FONT_SANS}" font-size="22" font-weight="750" fill="{c['on_bg']}">核心项目</text>
<text x="192" y="56" font-family="{FONT_SANS}" font-size="13.5" fill="{c['muted']}">自动读取组织下公开仓库、最新版本与 Star 数</text>
{''.join(card_parts)}
</svg>"""


def render_highlights(c, mode):
    W, H = 840, 266
    tiles = [
        ("cookie", "users", "多渠道与账号", "Player / Studio 与历史版本", "DPAPI 加密多账号切换", c["primary_c"], c["on_primary_c"], c["surface"], c["primary"]),
        ("clover", "puzzle", "Mods 与 FastFlags", "社区资源清单与多图预览", "免安装换字体与允许项标注", c["surface"], c["on_bg"], c["surface2"], c["primary"]),
        ("sunny", "overlay", "游戏内叠加层", "状态胶囊与顶部灵动岛", "即时 30 秒回放与快捷控制", c["tertiary_c"], c["on_tertiary_c"], c["surface"], c["tertiary"]),
        ("arch", "palette", "莫奈动态配色", "HCT 色阶与深浅高对比", "时段配色与多款启动样式", c["secondary_c"], c["on_secondary_c"], c["surface"], c["secondary"]),
    ]

    parts = []
    for i, (shape_kind, ico, title, l1, l2, bg, fg, badge_bg, ico_fg) in enumerate(tiles):
        tx = 28 + i * 200
        ty = 92
        bx, by = tx + 148, ty + 32
        if shape_kind == "cookie":
            shape_el = f'<path d="{scalloped(bx, by, 7, 21, 17.5, 10)}" fill="{badge_bg}"/>'
        elif shape_kind == "clover":
            shape_el = f'<path d="{clover_path(bx, by, 21)}" fill="{badge_bg}"/>'
        elif shape_kind == "sunny":
            shape_el = f'<path d="{scalloped(bx, by, 10, 21, 17.2, 0)}" fill="{badge_bg}"/>'
        else:
            shape_el = f'<path d="{arch_path(bx, by, 19)}" fill="{badge_bg}"/>'

        sub_op = "0.82" if bg != c["surface"] else "1"
        sub_col = fg if bg != c["surface"] else c["on_var"]
        parts.append(
            f'<g class="ht h{i+1}">'
            f'<rect x="{tx}" y="{ty}" width="186" height="146" rx="26" fill="{bg}"/>'
            f'{shape_el}'
            f'{icon_svg(ico, bx - 9, by - 9, 18, ico_fg)}'
            f'<text x="{tx + 18}" y="{ty + 78}" font-family="{FONT_SANS}" font-size="16" font-weight="750" fill="{fg}">{esc(title)}</text>'
            f'<text x="{tx + 18}" y="{ty + 104}" font-family="{FONT_SANS}" font-size="12" fill="{sub_col}" opacity="{sub_op}">{esc(l1)}</text>'
            f'<text x="{tx + 18}" y="{ty + 124}" font-family="{FONT_SANS}" font-size="12" fill="{sub_col}" opacity="{sub_op}">{esc(l2)}</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
<style>
  .ht{{opacity:0;transform:translateY(10px);animation:up .7s cubic-bezier(.38,1.21,.22,1) both}}
  .h1{{animation-delay:.06s}}.h2{{animation-delay:.14s}}.h3{{animation-delay:.22s}}.h4{{animation-delay:.30s}}
  @keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
  @media (prefers-reduced-motion:reduce){{.ht{{animation:none;opacity:1;transform:none}}}}
</style>
<rect width="{W}" height="{H}" rx="30" fill="{c['card']}"/>
<path d="{scalloped(50, 50, 8, 22, 18.5, 14)}" fill="{c['tertiary_c']}"/>
{icon_svg("sparkles", 40, 40, 20, c["tertiary"])}
<text x="86" y="57" font-family="{FONT_SANS}" font-size="22" font-weight="750" fill="{c['on_bg']}">功能亮点</text>
<text x="192" y="56" font-family="{FONT_SANS}" font-size="13.5" fill="{c['muted']}">克制的纯色色阶、实体物理弹簧动效与高可读性层级</text>
{''.join(parts)}
</svg>"""


def render_wave(c, mode):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="108" viewBox="0 0 840 108" fill="none">
<style>
  .w1{{animation:flow 14s linear infinite}}
  .w2{{animation:flow 9.5s linear infinite}}
  .w3{{animation:flow 7s linear infinite}}
  @keyframes flow{{from{{transform:translateX(0)}}to{{transform:translateX(-420px)}}}}
  @media (prefers-reduced-motion:reduce){{.w1,.w2,.w3{{animation:none}}}}
</style>
<clipPath id="wave-clip-{mode}"><rect width="840" height="108" rx="30"/></clipPath>
<g clip-path="url(#wave-clip-{mode})">
  <rect width="840" height="108" fill="{c['card']}"/>
  <path class="w1" d="M0 44 Q 105 16 210 44 T 420 44 T 630 44 T 840 44 T 1050 44 T 1260 44 V 108 H 0 Z" fill="{c['wave1']}"/>
  <path class="w2" d="M0 60 Q 105 34 210 60 T 420 60 T 630 60 T 840 60 T 1050 60 T 1260 60 V 108 H 0 Z" fill="{c['wave2']}"/>
  <path class="w3" d="M0 78 Q 105 58 210 78 T 420 78 T 630 78 T 840 78 T 1050 78 T 1260 78 V 108 H 0 Z" fill="{c['wave3']}"/>
</g>
</svg>"""


def render_readme(data):
    org = data["org"]
    links = []
    for repo in data["repos"][:4]:
        label = KNOWN_REPO_META.get(repo["name"], {}).get("link_label", repo["name"])
        links.append(f'<a href="{esc(repo["html_url"])}"><strong>{esc(label)}</strong></a>')
    if data.get("blog"):
        links.append(f'<a href="{esc(data["blog"])}">官方网站</a>')
    links.append(f'<a href="https://github.com/{esc(org)}/Flowstrap/releases">下载安装包</a>')
    links.append(f'<a href="https://github.com/{esc(org)}/Flowstrap/discussions">社区讨论</a>')
    links.append(f'<a href="https://github.com/{esc(org)}/Flowstrap/issues">问题反馈</a>')
    links_html = " ·\n  ".join(links)

    return f"""<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg" />
  <img src="assets/hero-dark.svg" width="100%" alt="{esc(data['org_name'])}" />
</picture>

<br />

<!-- PROFILE:START -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/overview-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/overview-light.svg" />
  <img src="assets/overview-dark.svg" width="100%" alt="{esc(data['org_name'])} 组织概览" />
</picture>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/projects-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/projects-light.svg" />
  <img src="assets/projects-dark.svg" width="100%" alt="{esc(data['org_name'])} 核心项目" />
</picture>
<!-- PROFILE:END -->

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/highlights-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/highlights-light.svg" />
  <img src="assets/highlights-dark.svg" width="100%" alt="{esc(data['org_name'])} 功能亮点" />
</picture>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/wave-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="assets/wave-light.svg" />
  <img src="assets/wave-dark.svg" width="100%" alt="" />
</picture>

<p>
  {links_html}
</p>

<sub>Flowstrap 是基于 GNU GPL v3.0 协议的独立第三方开源项目，与 Roblox Corporation 无隶属关系。部分功能处于持续迭代与实验阶段。</sub>

</div>
"""


def main():
    parser = argparse.ArgumentParser(description="Generate Flowstrap GitHub Organization Profile cards.")
    parser.add_argument("--org", default=os.environ.get("FLOWSTRAP_ORG", "Flowstrap"), help="GitHub organization login")
    parser.add_argument("--offline", action="store_true", help="Use offline sample data for local preview only")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.offline:
        data = json.loads(json.dumps(OFFLINE_SAMPLE))
        data["org"] = args.org
    else:
        try:
            data = fetch_live_org_data(args.org, token)
        except urllib.error.HTTPError as err:
            print(f"[flowstrap-profile] GitHub API HTTP {err.code}: {err.reason}", file=sys.stderr)
            sys.exit(1)
        except Exception as err:
            print(f"[flowstrap-profile] Failed to fetch GitHub org data: {err}", file=sys.stderr)
            sys.exit(1)

    os.makedirs(ASSETS_DIR, exist_ok=True)
    for mode, palette in THEMES.items():
        outputs = {
            f"hero-{mode}.svg": render_hero(palette, data, mode),
            f"overview-{mode}.svg": render_overview(palette, data, mode),
            f"projects-{mode}.svg": render_projects(palette, data, mode),
            f"highlights-{mode}.svg": render_highlights(palette, mode),
            f"wave-{mode}.svg": render_wave(palette, mode),
        }
        for filename, svg in outputs.items():
            with open(os.path.join(ASSETS_DIR, filename), "w", encoding="utf-8", newline="\n") as f:
                f.write(svg.strip() + "\n")

    with open(README_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_readme(data))

    print(
        f"[flowstrap-profile] Updated {data['org']}: "
        f"{data['repos_count']} repos, {data['stars']} stars, "
        f"latest={data['latest_release']} ({data['updated_at']})"
    )


if __name__ == "__main__":
    main()
