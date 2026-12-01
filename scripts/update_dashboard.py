"""Update README.md live report table and export sanitized data.json for the GitHub Pages dashboard."""

import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_FILE = ROOT / "upload_history.csv"
README_FILE = ROOT / "README.md"
TRENDING_FILE = ROOT / "work" / "trending_snapshot.json"
OUT_JSON = ROOT / "work" / "dashboard_data.json"
IST = timezone(timedelta(hours=5, minutes=30))


def load_uploads() -> list[dict]:
    if not CSV_FILE.exists():
        return []
    with CSV_FILE.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows


def load_trending() -> list[dict]:
    if not TRENDING_FILE.exists():
        return []
    try:
        return json.loads(TRENDING_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def update_readme(rows: list[dict], last_updated: str, channel_name: str = "PopZapScience"):
    if not README_FILE.exists():
        return
    txt = README_FILE.read_text(encoding="utf-8")
    uploaded = [r for r in rows if r.get("status") == "uploaded"]
    lines = [
        "<!-- DASHBOARD_START -->",
        "## Live Upload Report (Auto-Updated)",
        "",
        f"- **Channel:** {channel_name}",
        f"- **Total Uploaded:** {len(uploaded)}",
        f"- **Total Runs Logged:** {len(rows)}",
        f"- **Last Updated:** {last_updated}",
        f"- **Live Web Dashboard:** https://akshaychawla81.github.io/tiny-minds-tv-dashboard/",
        "",
        "| Date (IST) | Title | Visibility | Status | Link |",
        "|---|---|---|---|---|",
    ]
    for r in reversed(rows[-30:]):
        url = r.get("shorts_url", "")
        link = f"[Watch Short]({url})" if url else "-"
        title = (r.get("title") or "").replace("|", "-")
        lines.append(
            f"| {r.get('timestamp_ist', '')} | {title} | {r.get('privacy', '')} | {r.get('status', '')} | {link} |"
        )
    lines.append("<!-- DASHBOARD_END -->")
    block = "\n".join(lines)

    if "<!-- DASHBOARD_START -->" in txt and "<!-- DASHBOARD_END -->" in txt:
        before = txt.split("<!-- DASHBOARD_START -->")[0]
        after = txt.split("<!-- DASHBOARD_END -->", 1)[1]
        README_FILE.write_text(before + block + after, encoding="utf-8")
    else:
        README_FILE.write_text(txt.rstrip() + "\n\n" + block + "\n", encoding="utf-8")


def main():
    rows = load_uploads()
    trending = load_trending()
    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    channel_name = "PopZapScience"
    update_readme(rows, now_ist, channel_name)

    uploaded = [r for r in rows if r.get("status") == "uploaded"]
    payload = {
        "channel": channel_name,
        "channel_url": "https://www.youtube.com/channel/UCExbCF8qTWh02gwafITxeQA",
        "schedule": "Daily at 4:45 PM IST",
        "total_uploaded": len(uploaded),
        "total_runs": len(rows),
        "last_updated_ist": now_ist,
        "uploads": list(reversed(rows)),
        "trending_topics": trending[:8],
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Updated README.md and {OUT_JSON} ({len(rows)} rows, {len(trending)} trending)")


if __name__ == "__main__":
    main()
