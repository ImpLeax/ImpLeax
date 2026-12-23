"""Render the live statistics of the profile README as light and dark SVG files."""

import json
import os
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WIDTH, HALF = 846, 410

QUERY = """query($login: String!) { user(login: $login) { createdAt
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) { totalCount nodes { stargazerCount } }
  pinnedItems(first: 6, types: REPOSITORY) { nodes { ... on Repository {
    languages(first: 20) { edges { size node { name } } } } } }
  contributionsCollection { totalCommitContributions
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""

THEMES = {
    "dark": {"text": "#ffffff", "muted": "#a0a0a0", "line": "#3a3a3a",
             "shades": ("#ffffff", "#a6a6a6", "#6e6e6e", "#454545", "#2b2b2b")},
    "light": {"text": "#111111", "muted": "#5f5f5f", "line": "#d0d0d0",
              "shades": ("#111111", "#6b6b6b", "#9c9c9c", "#c4c4c4", "#e0e0e0")},
}

# Octicons, https://github.com/primer/octicons (MIT)
ICONS = {
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "git-commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "clock": "M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Zm7-3.25v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.751.751 0 0 1 7 8.25v-3.5a.75.75 0 0 1 1.5 0Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
    "flame": "M9.533.753V.752c.217 2.385 1.463 3.626 2.653 4.81C13.37 6.74 14.498 7.863 14.498 10c0 3.5-3 6-6.5 6S1.5 13.512 1.5 10c0-1.298.536-2.56 1.425-3.286.376-.308.862 0 1.035.454C4.46 8.487 5.581 8.419 6 8c.282-.282.341-.811-.003-1.5C4.34 3.187 7.035.75 8.77.146c.39-.137.726.194.763.607ZM7.998 14.5c2.832 0 5-1.98 5-4.5 0-1.463-.68-2.19-1.879-3.383l-.036-.037c-1.013-1.008-2.3-2.29-2.834-4.434-.322.256-.63.579-.864.953-.432.696-.621 1.58-.046 2.73.473.947.67 2.284-.278 3.232-.61.61-1.545.84-2.403.633a2.79 2.79 0 0 1-1.436-.874A3.198 3.198 0 0 0 3 10c0 2.53 2.164 4.5 4.998 4.5Z",
    "graph": "M1.5 1.75V13.5h13.75a.75.75 0 0 1 0 1.5H.75a.75.75 0 0 1-.75-.75V1.75a.75.75 0 0 1 1.5 0Zm14.28 2.53-5.25 5.25a.75.75 0 0 1-1.06 0L7 7.06 4.28 9.78a.751.751 0 0 1-1.042-.018.751.751 0 0 1-.018-1.042l3.25-3.25a.75.75 0 0 1 1.06 0L10 7.94l4.72-4.72a.751.751 0 0 1 1.042.018.751.751 0 0 1 .018 1.042Z",
    "trophy": "M3.217 6.962A3.75 3.75 0 0 1 0 3.25v-.5C0 1.784.784 1 1.75 1h1.356c.228-.585.796-1 1.462-1h6.864c.647 0 1.227.397 1.462 1h1.356c.966 0 1.75.784 1.75 1.75v.5a3.75 3.75 0 0 1-3.217 3.712 5.014 5.014 0 0 1-2.771 3.117l.144 1.446c.005.05.03.12.114.204.086.087.217.17.373.227.283.103.618.274.89.568.285.31.467.723.467 1.226v.75h1.25a.75.75 0 0 1 0 1.5H2.75a.75.75 0 0 1 0-1.5H4v-.75c0-.503.182-.916.468-1.226.27-.294.606-.465.889-.568.139-.048.266-.126.373-.227.084-.085.109-.153.114-.204l.144-1.446a5.015 5.015 0 0 1-2.77-3.117ZM4.5 1.568V5.5a3.5 3.5 0 1 0 7 0V1.568a.068.068 0 0 0-.068-.068H4.568a.068.068 0 0 0-.068.068Zm2.957 8.902-.12 1.204c-.093.925-.858 1.47-1.467 1.691a.766.766 0 0 0-.3.176c-.037.04-.07.093-.07.21v.75h5v-.75c0-.117-.033-.17-.07-.21a.766.766 0 0 0-.3-.176c-.609-.221-1.374-.766-1.466-1.69l-.12-1.204a5.064 5.064 0 0 1-1.087 0ZM13 2.5v2.872a2.25 2.25 0 0 0 1.5-2.122v-.5a.25.25 0 0 0-.25-.25H13Zm-10 0H1.75a.25.25 0 0 0-.25.25v.5c0 .98.626 1.813 1.5 2.122Z",
}


def fetch(login: str, token: str) -> dict:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def svg(width: int, height: int, label: str, theme: dict, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(label, quote=True)}">\n<style>'
        'text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;'
        f'font-size:14px;fill:{theme["text"]}}}.m{{fill:{theme["muted"]};font-size:13px}}.t{{font-size:17px;font-weight:600}}'
        f'.s{{font-weight:600}}.v{{font-size:26px;font-weight:700}}.c{{text-anchor:middle}}.r{{text-anchor:end}}</style>\n{body}\n</svg>\n'
    )


def icon(name: str, x: float, y: float, size: int, color: str) -> str:
    return f'<svg x="{x:g}" y="{y:g}" width="{size}" height="{size}" viewBox="0 0 16 16"><path fill="{color}" d="{ICONS[name]}"/></svg>'


def stats(user: dict, counts: list[int], theme: dict) -> str:
    repositories = user["repositories"]
    rows = [
        ("star", "Stars earned", sum(node["stargazerCount"] for node in repositories["nodes"])),
        ("git-commit", "Commits, last 12 months", user["contributionsCollection"]["totalCommitContributions"]),
        ("calendar", "Active days, last 12 months", sum(count > 0 for count in counts)),
        ("repo", "Public repositories", repositories["totalCount"]),
        ("clock", "On GitHub since", user["createdAt"][:4]),
    ]
    body = '<text x="0" y="18" class="t">GitHub stats</text>'
    for i, (name, label, value) in enumerate(rows):
        y = 52 + i * 27
        body += icon(name, 0, y - 13, 16, theme["text"])
        body += f'<text x="28" y="{y}">{label}</text><text x="{HALF - 34}" y="{y}" class="s r">{value}</text>'
    body += f'<path d="M{HALF - 1} 4V166" stroke="{theme["line"]}"/>'
    return svg(HALF, 172, "GitHub stats. " + ", ".join(f"{label}: {value}" for _, label, value in rows), theme, body)


def language_shares(repositories: list) -> list[tuple[str, float]]:
    """Average share per repository, so one large frontend does not hide the other projects."""
    shares = Counter()
    for repository in repositories:
        sizes = {edge["node"]["name"]: edge["size"] for edge in repository["languages"]["edges"]}
        for name, size in sizes.items():
            shares[name] += size / sum(sizes.values()) / len(repositories) * 100
    top = shares.most_common(4)
    return [*top, ("Other", max(0.0, 100 - sum(share for _, share in top)))]


def languages(shares: list[tuple[str, float]], theme: dict) -> str:
    left, width, x = 24, HALF - 24, 24.0
    body = f'<text x="{left}" y="18" class="t">Languages</text><text x="{left}" y="40" class="m">Average across pinned projects</text>'
    body += f'<clipPath id="r"><rect x="{left}" y="56" width="{width}" height="10" rx="5"/></clipPath><g clip-path="url(#r)">'
    for (_, share), color in zip(shares, theme["shades"]):
        part = width * share / 100
        body += f'<rect x="{x:.1f}" y="56" width="{max(part - 2, 1):.1f}" height="10" fill="{color}"/>'
        x += part
    body += "</g>"
    for i, ((name, share), color) in enumerate(zip(shares, theme["shades"])):
        cx, y = left + i % 2 * 200, 96 + i // 2 * 27
        body += f'<circle cx="{cx + 5}" cy="{y - 5}" r="5" fill="{color}" stroke="{theme["muted"]}" stroke-width=".6"/>'
        body += f'<text x="{cx + 20}" y="{y}">{escape(name)}</text><text x="{cx + 176}" y="{y}" class="s r">{share:.1f}%</text>'
    return svg(HALF, 172, "Languages. " + ", ".join(f"{name} {share:.1f}%" for name, share in shares), theme, body)


def streaks(counts: list[int]) -> tuple[int, int]:
    longest = run = 0
    for count in counts:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # Today may still be empty, that does not break the streak.
    current, days = 0, counts[:-1] if counts and not counts[-1] else counts
    for count in reversed(days):
        if not count:
            break
        current += 1
    return current, longest


def totals(days: list[dict], theme: dict) -> str:
    counts = [day["contributionCount"] for day in days]
    current, longest = streaks(counts)
    months = Counter()
    for day in days:
        months[day["date"][:7]] += day["contributionCount"]
    busiest = date.fromisoformat(max(months, key=months.get) + "-01")
    columns = [
        ("people", str(sum(counts)), "Contributions in 12 months"),
        ("flame", str(current), "Current streak, days") if current else ("graph", f"{busiest:%b %Y}", "Most active month"),
        ("trophy", str(longest), "Longest streak, days"),
    ]
    body, step = "", WIDTH / 3
    for i, (name, value, label) in enumerate(columns):
        x = step * (i + 0.5)
        body += icon(name, x - 11, 6, 22, theme["text"])
        body += f'<text x="{x:g}" y="59" class="v c">{value}</text><text x="{x:g}" y="82" class="m c">{label}</text>'
        if i:
            body += f'<path d="M{step * i:g} 10V80" stroke="{theme["line"]}"/>'
    return svg(WIDTH, 94, ", ".join(f"{label}: {value}" for _, value, label in columns), theme, body)


def activity(weeks: list, theme: dict) -> str:
    base, top, step = 130, 14, WIDTH / (len(weeks) - 1)
    sums = [sum(day["contributionCount"] for day in week) for week in weeks]
    points = [(i * step, base - total * (base - top) / max(max(sums), 1)) for i, total in enumerate(sums)]
    line = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        middle = (x1 + x2) / 2
        line += f" C{middle:.1f} {y1:.1f} {middle:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
    labels, last = "", -60.0
    for (x, _), week in zip(points, weeks):
        first = date.fromisoformat(week[0]["date"])
        if first.day <= 7 and x - last > 45 and x < WIDTH - 24:
            labels += f'<text x="{x:.1f}" y="{base + 21}" class="m">{first:%b}</text>'
            last = x
    body = (
        f'<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{theme["text"]}" stop-opacity=".32"/>'
        f'<stop offset="1" stop-color="{theme["text"]}" stop-opacity="0"/></linearGradient>'
        f'<path d="{line} V{base} H0 Z" fill="url(#a)"/>'
        f'<path d="M0 {base}H{WIDTH}" stroke="{theme["line"]}"/>'
        f'<path d="{line}" fill="none" stroke="{theme["text"]}" stroke-width="2" stroke-linecap="round"/>{labels}'
    )
    return svg(WIDTH, base + 28, f"Contributions per week, {sum(sums)} in the last 12 months", theme, body)


def main() -> None:
    user = fetch(os.environ["GITHUB_LOGIN"], os.environ["GITHUB_TOKEN"])
    weeks = [week["contributionDays"] for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]]
    days = [day for week in weeks for day in week]
    shares = language_shares(user["pinnedItems"]["nodes"])
    for mode, theme in THEMES.items():
        images = {
            "stats": stats(user, [day["contributionCount"] for day in days], theme),
            "languages": languages(shares, theme),
            "totals": totals(days, theme),
            "activity": activity(weeks, theme),
        }
        for name, image in images.items():
            (ASSETS / f"{name}-{mode}.svg").write_text(image, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
