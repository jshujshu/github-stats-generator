"""Generate top-langs.svg, a card of the languages used across your GitHub repos.

Runs in GitHub Actions with a GH_TOKEN secret. Standard library only, on purpose:
nothing from outside this repo runs next to the token.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com")
OUTPUT = Path("top-langs.svg")
PER_PAGE = 100
TOP = 5
# Left out of the card and of the total, so percentages are shares of the rest.
# Use the names GitHub shows in a repo's language bar.
EXCLUDED = {"CSS", "HTML", "Markdown", "Text"}
ATTEMPTS = 4

FONT = "Segoe UI,Tahoma,Geneva,Verdana,sans-serif"
BAR_COLORS = [
    "#8be9fd",  # Light blue
    "#ff79c6",  # Pink
    "#ffb86c",  # Orange
    "#50fa7b",  # Green
    "#bd93f9",  # Purple
]


def get(path, token):
    """GET a GitHub API path and return the parsed JSON, retrying server and network errors."""
    request = urllib.request.Request(
        API_URL + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "github-stats-generator",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    # Unredirected: urllib would otherwise send the token on to wherever a redirect points.
    request.add_unredirected_header("Authorization", f"Bearer {token}")

    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == ATTEMPTS:
                raise
        except OSError:  # connection errors and timeouts
            if attempt == ATTEMPTS:
                raise
        time.sleep(attempt**2)


def fetch_repos(token):
    """Return every repo the token can see, including private and organization ones."""
    repos = []
    page = 1
    while True:
        batch = get(f"/user/repos?type=all&per_page={PER_PAGE}&page={page}", token)
        repos.extend(batch)
        if len(batch) < PER_PAGE:
            return repos
        page += 1


def count_languages(repos, login, token):
    """Add up bytes per language over non-fork repos owned by the user or an organization.

    Languages in EXCLUDED are skipped.
    """
    sizes = {}
    for repo in repos:
        owner = repo["owner"]
        if repo["fork"] or (owner["login"] != login and owner["type"] != "Organization"):
            continue
        try:
            languages = get(f"/repos/{quote(owner['login'])}/{quote(repo['name'])}/languages", token)
        except (OSError, ValueError) as error:
            # Actions logs on a public repo are public, so don't name the repo: it may be private.
            print(f"Could not fetch languages for a repo: {error}", file=sys.stderr)
            continue
        for language, size in languages.items():
            if language not in EXCLUDED:
                sizes[language] = sizes.get(language, 0) + size
    return sizes


def number(value):
    """Format a float without an exponent or a trailing .0, both of which are noise in an SVG."""
    text = format(Decimal(repr(value)), "f")
    return text.removesuffix(".0")


def percent(value):
    """Format a percentage to two decimals, rounding halves up."""
    return f"{Decimal(value).quantize(Decimal('0.01'), ROUND_HALF_UP)}%"


def render_svg(languages):
    """Render (name, percentage) pairs as the card's SVG."""
    width = 495
    padding = 25
    title_height = 80
    row_height = 25
    bar_x = padding + 130
    label_space = 75  # room for a gap and "100.00%" after the longest bar
    bar_space = width - padding - bar_x - label_space
    height = title_height + len(languages) * row_height + padding
    text_style = f'font-family="{FONT}" font-size="14" fill="#C3D1D9"'

    rows = ""
    for i, (name, percentage) in enumerate(languages):
        y = title_height + i * row_height
        bar = percentage / 100 * bar_space
        rows += (
            f'<text x="{padding}" y="{y + 15}" {text_style}>{escape(name)}</text>'
            f'<rect x="{bar_x}" y="{y + 5}" width="{number(bar)}" height="12"'
            f' fill="{BAR_COLORS[i]}" rx="6" ry="6" />'
            f'<text x="{number(bar_x + bar + 10)}" y="{y + 15}" {text_style}>{percent(percentage)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
    <rect width="{width}" height="{height}" fill="#0D1117" rx="10" ry="10" />
    <text x="{padding}" y="{padding + 20}" font-family="{FONT}" font-size="20" font-weight="bold" fill="#58A6FF">Top Languages</text>
    <g>
      {rows}
    </g>
  </svg>"""


def main():
    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("Error: GH_TOKEN environment variable is not set.")

    login = get("/user", token)["login"]
    print(f"Authenticated as user: {login}")

    repos = fetch_repos(token)
    print(f"Found {len(repos)} repositories.")

    sizes = count_languages(repos, login, token)
    total = sum(sizes.values())
    if not total:
        sys.exit("No language data found.")

    top = sorted(sizes.items(), key=lambda item: item[1], reverse=True)[:TOP]
    svg = render_svg([(name, size / total * 100) for name, size in top])
    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Successfully generated {OUTPUT}")


if __name__ == "__main__":
    main()
