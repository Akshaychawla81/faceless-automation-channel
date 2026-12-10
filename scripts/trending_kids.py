"""Fetch live trending general-audience science YouTube Shorts using YouTube Data API v3.
Also reads PopZap Science's own top-performing Shorts so Gemini clones winning angles.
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
    "try this body trick science #shorts",
    "99% fail this human body test #shorts",
    "can you actually do this body test #shorts",
    "human body weird facts #shorts",
    "science myth busted #shorts",
    "optical illusion brain trick #shorts",
]


def _search_query(youtube, query: str, days: int | None, max_results: int = 15) -> list[dict]:
    kwargs = dict(
        part="snippet",
        q=query,
        type="video",
        videoDuration="short",
        order="viewCount",
        relevanceLanguage="en",
        safeSearch="strict",
        maxResults=max_results,
    )
    if days is not None:
        kwargs["publishedAfter"] = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    search_res = youtube.search().list(**kwargs).execute()
    video_ids = [
        item["id"]["videoId"]
        for item in search_res.get("items", [])
        if item.get("id", {}).get("videoId")
    ]
    if not video_ids:
        return []

    stats_res = youtube.videos().list(part="snippet,statistics", id=",".join(video_ids)).execute()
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
    return results


def fetch_channel_winners(
    secrets_file: Path | None = None,
    token_file: Path | None = None,
    max_winners: int = 5,
) -> list[dict]:
    """Fetch PopZap Science's own top-viewed science Shorts so Gemini clones winning angles."""
    secrets_path = secrets_file or Path(os.environ.get("YT_CLIENT_SECRET_PATH") or (ROOT / "client_secret.json"))
    token_path = token_file or Path(os.environ.get("YT_TOKEN_PATH") or (ROOT / "token.json"))
    if not token_path.exists():
        return []

    try:
        youtube = get_authenticated_service(secrets_path, token_path)
        ch = youtube.channels().list(part="contentDetails", mine=True).execute()
        uploads_id = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = youtube.playlistItems().list(part="contentDetails", playlistId=uploads_id, maxResults=25).execute()
        vids = [it["contentDetails"]["videoId"] for it in pl.get("items", [])]
        if not vids:
            return []

        stats = youtube.videos().list(part="snippet,statistics", id=",".join(vids)).execute()
        winners = []
        for v in stats.get("items", []):
            sn = v.get("snippet", {})
            st = v.get("statistics", {})
            title = sn.get("title", "")
            published = sn.get("publishedAt", "")
            views = int(st.get("viewCount", 0) or 0)
            # Ignore early Oct 2026 preschool uploads; keep only science/quiz Shorts with traction
            if published < "2026-11-20" or views < 10:
                continue
            winners.append(
                {
                    "video_id": v.get("id", ""),
                    "title": title,
                    "views": views,
                    "likes": int(st.get("likeCount", 0) or 0),
                }
            )
        winners.sort(key=lambda x: x["views"], reverse=True)
        return winners[:max_winners]
    except Exception as exc:
        print(f"Warning: channel winner lookup failed ({exc}); skipping.")
        return []


def fetch_trending_kids_shorts(
    secrets_file: Path | None = None,
    token_file: Path | None = None,
    max_results: int = 8,
    min_views: int = 250_000,
) -> list[dict]:
    secrets_path = secrets_file or Path(os.environ.get("YT_CLIENT_SECRET_PATH") or (ROOT / "client_secret.json"))
    token_path = token_file or Path(os.environ.get("YT_TOKEN_PATH") or (ROOT / "token.json"))

    if not token_path.exists():
        print("No token.json found for YouTube trending lookup; using built-in themes.")
        return []

    try:
        youtube = get_authenticated_service(secrets_path, token_path)
        query = random.choice(QUERIES)
        results = []
        for days in (21, 45, 90):
            candidates = _search_query(youtube, query, days=days, max_results=15)
            viral = [r for r in candidates if r["views"] >= min_views]
            if len(viral) >= 3:
                results = viral
                break
            if len(candidates) > len(results):
                results = candidates

        results.sort(key=lambda x: x["views"], reverse=True)
        results = results[:max_results]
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
