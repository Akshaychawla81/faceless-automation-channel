# Daily YouTube Shorts (Cloud Automation)

Runs every day at **9:00 AM IST (`03:30 UTC`)** on GitHub Actions (`$0` free tier) — even while your laptop is off — and uploads a **Deep Dive 3D** Short to **Tiny Minds TV**, logging every upload to `upload_history.csv`.

## Two Ways It Chooses Each Day's Video
1. **Queue mode:** Drop pre-built `faceless-shorts` project folders into `queue/<short-name>/`. Each day's run renders and uploads the next queued folder, then removes it.
2. **Full Auto AI mode (`GEMINI_API_KEY`):** If `queue/` is empty, `scripts/generate_daily_short.py` calls the free Gemini API to invent a fresh science / body *"What happens if...?"* Short (avoiding past topics in `history.json`), generates narration + word timing + 3D shots, renders MP4, and uploads it.

## Setup Checklist (2 minutes)
1. Create a **private** GitHub repository and push this folder:
   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. In your GitHub repo **Settings → Secrets and variables → Actions**, add:
   - `YT_CLIENT_SECRET_JSON`: full contents of `C:\Users\Dell\faceless-shorts\client_secret.json`
   - `YT_TOKEN_JSON`: full contents of `C:\Users\Dell\faceless-shorts\token.json` (authorized for **Tiny Minds TV**)
   - `GEMINI_API_KEY`: free API key from https://aistudio.google.com/apikey
3. In the **Actions** tab, enable workflows and click **Daily YouTube Short → Run workflow** to test immediately.

## Tracking & Reports
- **GitHub Actions tab:** Daily pass/fail status, logs, step summary with the live Shorts URL, and downloadable MP4 + contact sheet artifacts.
- **`upload_history.csv`:** Auto-committed after each run with timestamp, channel, video ID, Shorts URL, title, visibility, and status.
