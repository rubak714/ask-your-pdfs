"""Draw the badges of the README into docs/badges, so that no other website has to answer."""

from pathlib import Path

OUT = Path(__file__).parent.parent / "docs" / "badges"
BADGES = [
    ("python", "Python", "3.11 or newer", "#2563EB"),
    ("ollama", "Ollama", "on this computer", "#111827"),
    ("qwen3", "Qwen3 4B", "writes the answer", "#6D28D9"),
    ("chroma", "Chroma", "finds the meaning", "#C2410C"),
    ("sqlite", "SQLite", "finds the word", "#0E7490"),
    ("fastapi", "FastAPI", "web page", "#0F766E"),
    ("systems", "Tested on", "Linux and Windows", "#15803D"),
    ("license", "License", "MIT", "#BE185D"),
]


def badge(left: str, right: str, color: str) -> str:
    a, b = 7 * len(left) + 18, 7 * len(right) + 18
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{a + b}" height="24" role="img" \
aria-label="{left}: {right}">
<title>{left}: {right}</title>
<rect width="{a + b}" height="24" rx="6" fill="{color}"/>
<path d="M6 0H{a}V24H6a6 6 0 0 1 -6 -6V6a6 6 0 0 1 6 -6z" fill="#334155"/>
<g fill="#fff" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="12" \
text-anchor="middle">
<text x="{a / 2}" y="16" textLength="{a - 18}">{left}</text>
<text x="{a + b / 2}" y="16" font-weight="600" textLength="{b - 18}">{right}</text>
</g>
</svg>
"""


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, left, right, color in BADGES:
        (OUT / f"{name}.svg").write_text(badge(left, right, color), "utf-8", newline="\n")
