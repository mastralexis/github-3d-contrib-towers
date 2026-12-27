import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
LAYOUT = os.environ.get("TOWER_LAYOUT", "daily").strip().lower()
THEME = os.environ.get("TOWER_THEME", "both").strip().lower()
OUT_DIR = Path(os.environ.get("OUTPUT_DIR", "assets"))
OUT_PREFIX = os.environ.get("OUTPUT_PREFIX", "contrib-towers")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays {
            contributionCount
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "border": "#1F3B6D",
        "tower_top": (175, 228, 255),
        "tower_left": (45, 118, 224),
        "tower_right": (20, 62, 148),
        "tower_edge": "#7CC4FF",
        "base_tile": "#0F1D3A",
    },
    "light": {
        "border": "#C5D8F0",
        "tower_top": (110, 178, 245),
        "tower_left": (36, 114, 204),
        "tower_right": (18, 72, 148),
        "tower_edge": "#1B6EC2",
        "base_tile": "#DCE8F7",
    },
}

LAYOUT_CONFIG = {
    "daily": {
        "width": 900.0,
        "height": 220.0,
        "z_cam": 520.0,
        "step": 14.0,
        "half": 5.0,
        "min_h": 10.0,
        "max_h": 75.0,
        "tile_stroke": 0.5,
        "top_stroke": 0.6,
    },
    "weekly": {
        "width": 820.0,
        "height": 280.0,
        "z_cam": 440.0,
        "step": 46.0,
        "half": 16.5,
        "min_h": 14.0,
        "max_h": 105.0,
        "tile_stroke": 0.7,
        "top_stroke": 0.9,
    },
}


def fetch_weeks(username: str, token: str) -> list[dict]:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "github-contrib-towers",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")

    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def build_grid(weeks_raw: list[dict], layout: str) -> tuple[list[tuple[int, int, int]], int, int]:
    if layout == "weekly":
        weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks_raw]
        weekly = ([0] * max(0, 52 - len(weekly)) + weekly)[-52:]
        cols, rows = 13, 4
        grid = [(c, r, weekly[r * cols + c]) for r in range(rows) for c in range(cols)]
        return grid, cols, rows

    # Default: daily (53x7 exact GitHub calendar)
    grid = []
    for c, w in enumerate(weeks_raw):
        w_days = w["contributionDays"]
        row_offset = (7 - len(w_days)) if c == 0 else 0
        for i, d in enumerate(w_days):
            grid.append((c, row_offset + i, d["contributionCount"]))
    cols = max((c for c, _, _ in grid), default=52) + 1
    return grid, cols, 7


def render_towers_svg(
    username: str,
    grid: list[tuple[int, int, int]],
    cols: int,
    rows: int,
    layout: str,
    theme_name: str,
) -> str:
    t = THEMES[theme_name]
    cfg = LAYOUT_CONFIG[layout]
    max_val = max((val for _, _, val in grid), default=1) or 1

    w, h_svg = cfg["width"], cfg["height"]
    cx_center, cy_center = w / 2.0, h_svg / 2.0
    z_cam = cfg["z_cam"]
    step, half = cfg["step"], cfg["half"]

    r_top, g_top, b_top = t["tower_top"]
    r_left, g_left, b_left = t["tower_left"]
    r_right, g_right, b_right = t["tower_right"]

    def project(x: float, y: float, z: float) -> tuple[float, float]:
        s = z_cam / (z_cam - z)
        return cx_center + (x - cx_center) * s, cy_center + (y - cy_center) * s

    def pts_str(pts: list[tuple[float, float]]) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    # Sort farthest-from-center first (painter's algorithm)
    cells = []
    for c, r, val in grid:
        gx = cx_center + (c - (cols - 1) / 2.0) * step
        gy = cy_center + (r - (rows - 1) / 2.0) * step
        dist2 = (gx - cx_center) ** 2 + (gy - cy_center) ** 2
        cells.append((dist2, gx, gy, val))
    cells.sort(key=lambda item: item[0], reverse=True)

    towers = []
    for _, gx, gy, val in cells:
        b_tl = (gx - half, gy - half)
        b_tr = (gx + half, gy - half)
        b_br = (gx + half, gy + half)
        b_bl = (gx - half, gy + half)

        if val == 0:
            towers.append(
                f'<polygon points="{pts_str([b_tl, b_tr, b_br, b_bl])}" '
                f'fill="{t["base_tile"]}" fill-opacity="0.35" '
                f'stroke="{t["border"]}" stroke-width="{cfg["tile_stroke"]}" stroke-opacity="0.45" />'
            )
            continue

        norm = (val / max_val) ** 0.72
        z_top = cfg["min_h"] + norm * cfg["max_h"]
        alpha = 0.38 + 0.54 * norm

        t_tl = project(*b_tl, z_top)
        t_tr = project(*b_tr, z_top)
        t_br = project(*b_br, z_top)
        t_bl = project(*b_bl, z_top)

        faces = []
        if gx - half > cx_center:
            faces.append(
                f'<polygon points="{pts_str([b_tl, b_bl, t_bl, t_tl])}" '
                f'fill="rgb({r_left},{g_left},{b_left})" fill-opacity="{alpha:.2f}" />'
            )
        if gx + half < cx_center:
            faces.append(
                f'<polygon points="{pts_str([b_tr, b_br, t_br, t_tr])}" '
                f'fill="rgb({r_left},{g_left},{b_left})" fill-opacity="{alpha:.2f}" />'
            )
        if gy - half > cy_center:
            faces.append(
                f'<polygon points="{pts_str([b_tl, b_tr, t_tr, t_tl])}" '
                f'fill="rgb({r_right},{g_right},{b_right})" fill-opacity="{alpha:.2f}" />'
            )
        if gy + half < cy_center:
            faces.append(
                f'<polygon points="{pts_str([b_bl, b_br, t_br, t_bl])}" '
                f'fill="rgb({r_right},{g_right},{b_right})" fill-opacity="{alpha:.2f}" />'
            )

        faces.append(
            f'<polygon points="{pts_str([t_tl, t_tr, t_br, t_bl])}" '
            f'fill="rgb({r_top},{g_top},{b_top})" fill-opacity="{min(0.95, alpha + 0.15):.2f}" '
            f'stroke="{t["tower_edge"]}" stroke-width="{cfg["top_stroke"]}" stroke-opacity="0.85" />'
        )
        towers.append(f"<g>{''.join(faces)}</g>")

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(w)}" height="{int(h_svg)}" '
        f'viewBox="0 0 {int(w)} {int(h_svg)}" role="img" '
        f'aria-label="3D contribution towers for {html.escape(username)}">\n'
        f"  {''.join(towers)}\n"
        f"</svg>\n"
    )


def main() -> None:
    if not USERNAME or not TOKEN:
        raise SystemExit("Both GITHUB_USERNAME and GITHUB_TOKEN must be set.")
    if LAYOUT not in LAYOUT_CONFIG:
        raise SystemExit(f"Invalid layout '{LAYOUT}'. Choose 'daily' or 'weekly'.")
    if THEME not in ("dark", "light", "both"):
        raise SystemExit(f"Invalid theme '{THEME}'. Choose 'dark', 'light', or 'both'.")

    weeks_raw = fetch_weeks(USERNAME, TOKEN)
    grid, cols, rows = build_grid(weeks_raw, LAYOUT)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    themes = ("dark", "light") if THEME == "both" else (THEME,)

    for theme_name in themes:
        svg = render_towers_svg(USERNAME, grid, cols, rows, LAYOUT, theme_name)
        out_path = OUT_DIR / f"{OUT_PREFIX}-{theme_name}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path} ({LAYOUT}, {theme_name})")


if __name__ == "__main__":
    main()
