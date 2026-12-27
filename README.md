# github-3d-contrib-towers

A zero-dependency GitHub Action that turns your last year of GitHub contributions into transparent, top-down 3D SVG towers—inspired by the classic PS2 boot screen.

## Layouts

Choose between two layouts using the `layout` input:

- **`daily`** *(default)* — Exact `53 × 7` GitHub contribution grid (one tower per day).
- **`weekly`** — Compact `13 × 4` grid of chunkier monoliths (one tower per week, 52 weeks total).

*(Tip: Drop your generated `daily` and `weekly` sample SVGs in an `examples/` folder and embed them here so visitors can compare both at a glance.)*

---

## Quick Start

### 1. Add the Workflow

Create `.github/workflows/contrib-towers.yml` in your profile repository (`<username>/<username>`):

```yaml
name: Update 3D Contribution Towers

on:
  schedule:
    - cron: "30 0 * * *" # Daily at 00:30 UTC
  workflow_dispatch:

permissions:
  contents: write

jobs:
  generate:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Generate 3D contribution towers
        uses: mastralexis/github-contrib-towers@v1
        with:
          layout: daily # Change to 'weekly' for fewer, chunkier towers
          theme: both   # 'dark', 'light', or 'both'

      - name: Commit generated SVGs
        run: |
          if [ -z "$(git status --porcelain assets/)" ]; then
            exit 0
          fi
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add assets/contrib-towers-*.svg
          git commit -m "chore: update 3D contribution towers"
          git push
```

### 2. Run It Once

Open your repository's **Actions** tab → **Update 3D Contribution Towers** → **Run workflow**.

### 3. Embed in Your Profile `README.md`

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/contrib-towers-dark.svg" />
    <img src="assets/contrib-towers-light.svg" width="100%" alt="3D Contribution Towers" />
  </picture>
</p>
```

---

## Inputs

| Input | Default | Description |
| :--- | :--- | :--- |
| `github_username` | Repository owner | GitHub username to fetch contributions for |
| `github_token` | `github.token` | Token for GitHub GraphQL API (pass a PAT with `read:user` to include private contributions) |
| `layout` | `daily` | `daily` (`53 × 7` many towers) or `weekly` (`13 × 4` few towers) |
| `theme` | `both` | `dark`, `light`, or `both` |
| `output_dir` | `assets` | Output directory for generated SVGs |
| `output_prefix` | `contrib-towers` | Filename prefix (`<prefix>-dark.svg`, `<prefix>-light.svg`) |
