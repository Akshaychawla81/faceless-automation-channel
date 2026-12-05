"""Direct, 100% free YouTube Shorts uploader using official YouTube Data API v3.
Works on both Windows and Linux (GitHub Actions) and logs every upload to upload_history.csv.
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
]
IST = timezone(timedelta(hours=5, minutes=30))
ROOT_DIR = Path(__file__).resolve().parent


def get_authenticated_service(secrets_file: Path, token_file: Path):
    from googleapiclient.discovery import build
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_info(
            json.loads(token_file.read_text(encoding="utf-8-sig")), SCOPES
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing YouTube credentials...", flush=True)
            creds.refresh(Request())
            token_file.write_text(creds.to_json(), encoding="utf-8")
        else:
            if not secrets_file.exists():
                raise SystemExit(f"Missing OAuth client secrets file: {secrets_file}")
            if os.environ.get("CI"):
                raise SystemExit(
                    "YT_TOKEN_JSON is missing or cannot be refreshed in CI. Re-authorize locally and update the secret."
                )
            flow = InstalledAppFlow.from_client_config(
                json.loads(secrets_file.read_text(encoding="utf-8-sig")), scopes=SCOPES
            )
            creds = flow.run_local_server(port=8080, prompt="consent", access_type="offline")
            token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def get_channel_info(youtube) -> tuple[str, str]:
    try:
        res = youtube.channels().list(part="snippet", mine=True).execute()
        items = res.get("items", [])
        if items:
            return items[0]["id"], items[0]["snippet"]["title"]
    except Exception as exc:
        print(f"Warning: could not fetch channel info: {exc}")
    return "", ""


def append_history(
    history_csv: Path,
    channel_id: str,
    channel_title: str,
    video_id: str,
    title: str,
    privacy: str,
    status: str,
):
    is_new = not history_csv.exists()
    shorts_url = f"https://youtube.com/shorts/{video_id}" if video_id else ""
    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    with history_csv.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(
                [
                    "timestamp_ist",
                    "channel_id",
                    "channel_title",
                    "video_id",
                    "shorts_url",
                    "title",
                    "privacy",
                    "status",
                ]
            )
        writer.writerow(
            [now_ist, channel_id, channel_title, video_id, shorts_url, title, privacy, status]
        )

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as sf:
            sf.write("### Daily YouTube Short Upload Report\n\n")
            sf.write(f"- **Channel:** {channel_title} (`{channel_id}`)\n")
            sf.write(f"- **Title:** {title}\n")
            sf.write(f"- **Visibility:** `{privacy}`\n")
            sf.write(f"- **Status:** `{status}`\n")
            if shorts_url:
                sf.write(f"- **Shorts URL:** {shorts_url}\n")


def resolve_publish_at(spec: str, now_utc: datetime | None = None) -> str:
    """Resolve HH:MM (UTC) or ISO timestamp to a future YouTube publishAt UTC string."""
    raw = (spec or "").strip()
    if not raw:
        return ""
    now = now_utc or datetime.now(timezone.utc)
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", raw)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2))
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            raise ValueError(f"Invalid UTC HH:MM time: {raw}")
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now + timedelta(minutes=10):
            target += timedelta(days=1)
        return target.strftime("%Y-%m-%dT%H:%M:%SZ")

    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    target = parsed.astimezone(timezone.utc)
    if target <= now + timedelta(minutes=2):
        raise ValueError(f"Explicit publishAt timestamp must be in the future: {raw}")
    return target.strftime("%Y-%m-%dT%H:%M:%SZ")


def upload_video(
    youtube,
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    category_id: str,
    privacy_status: str,
    made_for_kids: bool = True,
    publish_at: str = "",
):
    from googleapiclient.http import MediaFileUpload

    effective_privacy = "private" if publish_at else privacy_status
    sched_note = f" | PublishAt: {publish_at}" if publish_at else ""
    print(
        f"Uploading: {video_path.name} | Title: {title} | Visibility: {effective_privacy}{sched_note} | MadeForKids: {made_for_kids}"
    )
    status_body = {
        "privacyStatus": effective_privacy,
        "selfDeclaredMadeForKids": made_for_kids,
        "embeddable": True,
    }
    if publish_at:
        status_body["publishAt"] = publish_at
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags,
            "categoryId": str(category_id),
            "defaultLanguage": "en",
        },
        "status": status_body,
    }
    media = MediaFileUpload(str(video_path), chunksize=4 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part=",".join(body.keys()), body=body, media_body=media)

    response = None
    last_pct = -1
    retries = 0
    while response is None:
        try:
            status, response = request.next_chunk()
            retries = 0
        except Exception as exc:
            retries += 1
            if retries > 4:
                raise
            import time
            wait_s = 2 ** retries
            print(f"Transient upload error ({exc}); retrying in {wait_s}s ({retries}/4)...", flush=True)
            time.sleep(wait_s)
            continue
        if status:
            pct = int(status.progress() * 100)
            if pct != last_pct and pct % 20 == 0:
                print(f"Upload progress: {pct}%", flush=True)
                last_pct = pct

    video_id = response.get("id", "")
    print(f"Upload complete! Video ID: {video_id}")
    print(f"Shorts URL: https://youtube.com/shorts/{video_id}")
    return video_id


def main():
    parser = argparse.ArgumentParser(description="Upload YouTube Shorts")
    parser.add_argument("target", help="Path to project directory or MP4 video file")
    parser.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public")
    parser.add_argument("--category", default="27", help="27=Education, 23=Comedy")
    parser.add_argument("--secrets", default=None, help="Path to client_secret.json")
    parser.add_argument("--token", default=None, help="Path to token.json")
    parser.add_argument(
        "--made-for-kids",
        choices=["true", "false"],
        default=os.environ.get("YT_MADE_FOR_KIDS", "false").lower(),
        help="COPPA Made-for-Kids declaration (default: false)",
    )
    parser.add_argument(
        "--publish-at-utc",
        default=os.environ.get("YT_PUBLISH_AT_UTC", ""),
        help="Schedule go-live time in UTC (HH:MM like 13:00 for 6:30 PM IST, or ISO UTC); forces private + publishAt",
    )
    args = parser.parse_args()
    made_for_kids = args.made_for_kids == "true"
    publish_at = resolve_publish_at(args.publish_at_utc)
    logged_privacy = f"scheduled:{publish_at}" if publish_at else args.privacy

    target_path = Path(args.target).resolve()
    secrets_file = Path(args.secrets or os.environ.get("YT_CLIENT_SECRET_PATH") or (ROOT_DIR / "client_secret.json"))
    token_file = Path(args.token or os.environ.get("YT_TOKEN_PATH") or (ROOT_DIR / "token.json"))
    history_csv = ROOT_DIR / "upload_history.csv"

    if target_path.is_dir():
        renders_dir = target_path / "renders"
        mp4_files = sorted(renders_dir.glob("*.mp4"))
        if not mp4_files:
            raise SystemExit(f"No rendered MP4 found in {renders_dir}")
        video_path = mp4_files[0]
        script_file = target_path / "script.json"
        title = f"{target_path.name} #Shorts"
        description = f"{title}\n\n#Shorts"
        tags = ["Shorts", "Science"]
        if script_file.exists():
            sc = json.loads(script_file.read_text(encoding="utf-8"))
            title = sc.get("yt_title") or f"{sc.get('title', target_path.name)} #Shorts"
            description = sc.get("yt_description") or f"{title}\n\n#Shorts"
            tags = sc.get("yt_tags") or ["Shorts", "Science"]
    else:
        video_path = target_path
        title = f"{video_path.stem} #Shorts"
        description = f"{title}\n\n#Shorts"
        tags = ["Shorts"]

    youtube = get_authenticated_service(secrets_file, token_file)
    channel_id, channel_title = get_channel_info(youtube)
    try:
        video_id = upload_video(
            youtube,
            video_path,
            title,
            description,
            tags,
            args.category,
            args.privacy,
            made_for_kids=made_for_kids,
            publish_at=publish_at,
        )
        append_history(history_csv, channel_id, channel_title, video_id, title, logged_privacy, "uploaded")
    except Exception:
        append_history(history_csv, channel_id, channel_title, "", title, logged_privacy, "failed")
        raise


if __name__ == "__main__":
    main()
