"""Fetch live trending kids-learning YouTube Shorts using the authenticated YouTube Data API v3.
Falls back gracefully to curated kids-learning themes if search fails.
"""

import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from upload_to_youtube import get_authenticated_service
QUERIES = [
    "science facts for kids why #shorts",
    "human body facts for kids #shorts",
    "kids science myth busted #shorts",
    "amazing science facts for kids #shorts",
    "how things work science for kids #shorts",
    "everyday physics experiments for kids #shorts",
]


def fetch_trending_kids_shorts(
    secrets_file: Path | None = None,
    token_file: Path | None = None,
    max_results: int = 8,
) -> list[dict]:
    secrets_path = secrets_file or Path(os.environ.get("YT_CLIENT_SECRET_PATH") or (ROOT / "client_secret.json"))
    token_path = token_file or Path(os.environ.get("YT_TOKEN_PATH") or (ROOT / "token.json"))

    if not token_path.exists():
        print("No token.json found for YouTube trending lookup; using built-in themes.")
        return []

    try:
        youtube = get_authenticated_service(secrets_path, token_path)
        query = random.choice(QUERIES)
        since = (datetime.now(timezone.utc) - timedelta(days=21)).strftime("%Y-%m-%dT%H:%M:%SZ")

        search_res = (
            youtube.search()
            .list(
                part="snippet",
                q=query,
                type="video",
                videoDuration="short",
                order="viewCount",
                publishedAfter=since,
                relevanceLanguage="en",
                safeSearch="strict",
                maxResults=max_results,
            )
            .execute()
        )
        video_ids = [
            item["id"]["videoId"]
            for item in search_res.get("items", [])
            if item.get("id", {}).get("videoId")
        ]
        if not video_ids:
            return []

        stats_res = (
            youtube.videos()
            .list(part="snippet,statistics", id=",".join(video_ids))
            .execute()
        )
        results = []
        for v in stats_res.get("items", []):
            sn = v.get("snippet", {})
            st = v.get("statistics", {})
            results.append(
                {
                    "video_id": v.get("id", ""),
                    "title": sn.get("title", ""),
                    "channel": sn.get("channelTitle", ""),
                    "views": int(st.get("viewCount", 0) or 0),
                    "tags": sn.get("tags", [])[:8],
                    "query": query,
                }
            )
        results.sort(key=lambda x: x["views"], reverse=True)
        out_path = ROOT / "work" / "trending_snapshot.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Found {len(results)} trending kids Shorts for query: {query}")
        return results
    except Exception as exc:
        print(f"Warning: trending lookup failed ({exc}); using curated kids formats.")
        return []


if __name__ == "__main__":
    items = fetch_trending_kids_shorts()
    for i, item in enumerate(items, 1):
        print(f"{i}. [{item['views']:,} views] {item['title']} ({item['channel']})")
