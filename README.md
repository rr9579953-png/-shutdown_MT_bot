# R10 — Telegram AI Bot Assistant

A complete AI-powered Telegram bot with multi-agent routing, self-update capabilities, and 24/7 free hosting management.

## Features

- **`1@` Task Prefix** — Send any task by starting with `1@` (e.g., `1@ design a shirt`)
- **AI Manager** — Routes to best AI: Gemini (primary), Groq (speed), DeepSeek (code), OpenRouter (fallback)
- **Mini Agents** — Researcher, Designer, Marketer, Data Entry auto-detected from keywords
- **Self-Update** — `/update [feature]` generates code with Gemini and pushes to GitHub
- **Officer** — Pings all deployments every 14 minutes to prevent free-tier sleep
- **SmartRouter** — Manages Render, Railway, Koyeb, Fly.io with failover
- **TermuxHands** — Execute shell commands from Telegram
- **Storage** — MongoDB (memories), Google Sheets (finance), Cloudinary (images)

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/r10bot.git
cd r10bot
cp .env.example .env
# Edit .env with your API keys
```

### 2. Install and run locally

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 3. Set webhook (after deployment)

After deploying, set your webhook URL in `.env`:
```
WEBHOOK_URL=https://your-app.onrender.com
```

Then restart the app — it will auto-register the webhook with Telegram.

## Deployment

### Render (Recommended)

1. Push to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your GitHub repo
4. Add all environment variables from `.env.example`
5. Deploy — Render uses `render.yaml` automatically

### Railway

1. Push to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Add environment variables in Railway dashboard
4. Railway uses `railway.json` automatically

### Koyeb

1. Push to GitHub
2. Go to [koyeb.com](https://koyeb.com) → Create App
3. Connect GitHub repo, set env vars
4. Uses Dockerfile automatically

### Fly.io

```bash
fly auth login
fly launch --name r10bot
fly secrets set TELEGRAM_BOT_TOKEN=xxx GEMINI_API_KEY=xxx ...
fly deploy
```

## Commands

| Command | Description |
|---------|-------------|
| `1@ [task]` | Send any task to R10 |
| `/start` | Welcome message |
| `/help` | All commands |
| `/status` | Platform health |
| `/ping` | Manual platform ping |
| `/history` | Last 5 tasks |
| `/memory [key] [value]` | Save/view memories |
| `/update [feature]` | Generate & push new feature to GitHub |
| `/run [command]` | Execute shell command |
| `/income [amount] [category] [note]` | Log income |
| `/expense [amount] [category] [note]` | Log expense |
| `/finance` | Financial summary |
| `/repo` | GitHub repo info |

## Environment Variables

See `.env.example` for the complete list.

**Required:**
- `TELEGRAM_BOT_TOKEN`
- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `DEEPSEEK_API_KEY`
- `MONGODB_URI`

**Optional:**
- `OPENROUTER_API_KEY` — fallback AI
- `CLOUDINARY_*` — image storage
- `GITHUB_PAT` + `GITHUB_REPO` — self-update
- `GOOGLE_SHEETS_*` — finance tracking
- `RENDER_URL`, `RAILWAY_URL`, etc. — officer pinging

## File Structure

```
r10bot/
├── main.py                    # FastAPI app + Telegram bot handlers
├── ai_manager.py              # Multi-AI routing (Gemini/Groq/DeepSeek/OpenRouter)
├── smart_router.py            # Multi-platform health management
├── officer.py                 # 14-minute keep-alive pinger
├── termux_hands.py            # Shell command executor
├── github_chef.py             # GitHub self-update pusher
├── agents/
│   ├── researcher.py          # Research agent
│   ├── designer.py            # Design agent
│   ├── marketer.py            # Marketing agent
│   └── data_entry.py          # Data entry agent
├── services/
│   ├── mongodb_service.py     # MongoDB memories & task history
│   ├── cloudinary_service.py  # Image storage
│   └── sheets_service.py      # Google Sheets finance
├── requirements.txt
├── Procfile                   # For Render/Railway/Koyeb
├── Dockerfile
├── render.yaml
├── railway.json
├── koyeb.yaml
├── fly.toml
└── .github/workflows/deploy.yml
```
