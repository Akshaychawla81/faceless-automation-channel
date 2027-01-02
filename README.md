# PopZapScience — Daily Kids Science Shorts (Cloud Automation)

Runs every day at **4:45 PM IST (`11:15 UTC`)** on GitHub Actions (`$0` free tier) — even while your laptop is off — finds trending kids-science Shorts on YouTube, creates an original bright 2D cartoon science Short, and uploads it to **PopZapScience** (`made_for_kids: true`), logging every upload to `upload_history.csv`.

## How Each Daily Video Is Created
1. **Live Trending Discovery (`scripts/trending_kids.py`):** Uses your YouTube Data API credentials to search top-performing recent kids-science & human-body Shorts for topic & hook inspiration.
2. **Original Kids Script & 2D Animation (`scripts/generate_daily_short.py`):** Calls the free Gemini API (`GEMINI_API_KEY`) to create an original 18–24 s script (`af_bella` / `am_puck` voice, simple 1–3 word yellow-highlighted captions, bright 2D HTML5 Canvas scenes & `kid` mascot, `bed` background music). *(Or drop pre-made projects into `queue/` to upload queued items first.)*
3. **Upload & Report (`upload_to_youtube.py`):** Publishes to **PopZapScience** with `selfDeclaredMadeForKids: true`, saves the MP4 & contact sheet as workflow artifacts, and logs every run in `upload_history.csv` + GitHub Actions Step Summary.

## Setup Checklist (2 minutes)
1. Create a **private** GitHub repository and push this folder:
   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. In your GitHub repo **Settings → Secrets and variables → Actions**, add:
   - `YT_CLIENT_SECRET_JSON`: contents of `C:\Users\Dell\faceless-shorts\client_secret.json`
   - `YT_TOKEN_JSON`: contents of `C:\Users\Dell\faceless-shorts\token.json` (already linked to **PopZapScience**)
   - `GEMINI_API_KEY`: free key from https://aistudio.google.com/apikey
3. In the **Actions** tab, enable workflows and click **Daily YouTube Short → Run workflow** to test immediately.

<!-- DASHBOARD_START -->
## Live Upload Report (Auto-Updated)

- **Channel:** PopZap Science
- **Total Uploaded:** 41
- **Total Runs Logged:** 41
- **Last Updated:** 2027-01-02 15:18:38 IST
- **Live Web Dashboard:** https://akshaychawla81.github.io/tiny-minds-tv-dashboard/

| Date (IST) | Title | Visibility | Status | Link |
|---|---|---|---|---|
| 2027-01-02 15:18:37 IST | I Bet You Can't Make a Fist! 🤯 #Shorts | scheduled:2027-01-02T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/x3f6O8TV43s) |
| 2027-01-01 16:02:55 IST | I Can Make You HEAR This Silent Video! 😱 #Shorts | scheduled:2027-01-01T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/KivaLSGgQBI) |
| 2026-12-31 15:30:26 IST | You Can't Stand Up From This Chair! 🤯 #Shorts | scheduled:2026-12-31T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/04OFXEQcYnY) |
| 2026-12-30 15:40:02 IST | You Can't Swallow 5 Times! ⚡ #Shorts | scheduled:2026-12-30T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/zgMJLfaJ8jo) |
| 2026-12-30 11:16:43 IST | I Can Make You Feel Two Noses! 🚀 #Shorts | public | uploaded | [Watch Short](https://youtube.com/shorts/Z6Q1tteyw6Q) |
| 2026-12-29 15:48:34 IST | Why Golf Balls Are BUMPY! ⛳ #Shorts | scheduled:2026-12-29T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/8di0OaJb6DQ) |
| 2026-12-28 16:10:50 IST | Why Onions REALLY Make You Cry! 🧅 #Shorts | scheduled:2026-12-28T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/mWq6k2KR9yE) |
| 2026-12-27 15:11:45 IST | Why Coffee Stains Have Dark Edges! ☕️ #Shorts | scheduled:2026-12-27T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/_8nMpzajPc8) |
| 2026-12-26 14:48:50 IST | Why Bruises Turn Yellow! 🫐 #Shorts | scheduled:2026-12-26T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/OZSULKDQ3gA) |
| 2026-12-25 15:14:24 IST | Why Popcorn REALLY Explodes! 🍿 #Shorts | scheduled:2026-12-25T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/T6imWK4rLk0) |
| 2026-12-24 15:12:19 IST | Why Soap REALLY Destroys Viruses! 🧼 #Shorts | scheduled:2026-12-24T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/_DyPGnvAv74) |
| 2026-12-22 14:08:09 IST | Why Metal Feels COLDER Than Wood! ❄️ #Shorts | scheduled:2026-12-23T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/WhiwFpQoSIw) |
| 2026-12-22 14:02:19 IST | What Happens If You NEVER Pull a Splinter? 🤯 #Shorts | scheduled:2026-12-22T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/Vq9cjuEjZj4) |
| 2026-12-20 21:18:48 IST | This Is What Happens If You Swallow a Battery! 🚨 #Shorts | scheduled:2026-12-21T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/yBBOm1vVJIo) |
| 2026-12-20 20:57:49 IST | Why Microwave Doors Have Tiny Holes! 🤯 #Shorts | public | uploaded | [Watch Short](https://youtube.com/shorts/tpPUoIzPGnY) |
| 2026-12-18 14:32:26 IST | I Can Put A Hole Through Your Hand! 🚀 #Shorts | scheduled:2026-12-18T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/KhIBTNX1HPk) |
| 2026-12-16 19:23:57 IST | Your Head Is Older Than Your Feet! 🧠 #Shorts | scheduled:2026-12-17T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/rt7lGTOw9Z0) |
| 2026-12-16 03:56:50 IST | This Teaspoon Weighs More Than a Mountain! 📮 #Shorts | scheduled:2026-12-16T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/TxE-mf0bUCY) |
| 2026-12-13 22:58:52 IST | Watch These Yellow Dots VANISH! 🤯 #Shorts | public | uploaded | [Watch Short](https://youtube.com/shorts/xa6Uv7HSx0Y) |
| 2026-12-13 22:34:41 IST | 99% FAIL This Finger Test! 🤯 #Shorts | scheduled:2026-12-15T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/b3LtfKA1w5I) |
| 2026-12-13 22:23:19 IST | Your Foot CAN'T Draw a 6! 🤯 #Shorts | scheduled:2026-12-14T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/3WBWwJfW7do) |
| 2026-12-13 21:25:38 IST | You Can't Touch Toes To Wall! ⚡ #Shorts | scheduled:2026-12-13T16:30:00Z | uploaded | [Watch Short](https://youtube.com/shorts/jJy0mhdGrKE) |
| 2026-12-12 00:25:31 IST | 99% FAIL This Finger Test! 🖐️ #Shorts | scheduled:2026-12-12T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/IbfhX4q1nnE) |
| 2026-12-11 01:07:25 IST | Try the GHOST ARM Challenge! 👻 #Shorts | scheduled:2026-12-11T16:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/Yo4aN7TXdbQ) |
| 2026-12-11 00:59:19 IST | Can You SNEEZE With Your Eyes Open? 😳 #Shorts | scheduled:2026-12-11T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/NSfoSufiwBU) |
| 2026-12-10 05:28:36 IST | You Can't Hum Holding Your Nose! 👃 #Shorts | scheduled:2026-12-10T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/db2aIWoPBcI) |
| 2026-12-09 03:00:42 IST | Can You Fold Paper 7 Times? 📄 #Shorts | scheduled:2026-12-09T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/vFz0pTSjbsQ) |
| 2026-12-08 04:04:04 IST | Can You Tickle Yourself? 🫵 #Shorts | scheduled:2026-12-08T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/KiRr53u-dic) |
| 2026-12-06 15:00:03 IST | Why Your Foot Falls Asleep! ⚡ #Shorts | scheduled:2026-12-06T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/cGrBnsQ6Io0) |
| 2026-12-05 18:01:55 IST | Are WORMS Eating Your Teeth? 🐛 #Shorts | scheduled:2026-12-05T13:00:00Z | uploaded | [Watch Short](https://youtube.com/shorts/0gya3lsTPQ4) |
<!-- DASHBOARD_END -->
