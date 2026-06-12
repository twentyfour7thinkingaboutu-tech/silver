# SilverSMM24 Telegram Bot

A production-ready, owner-only Telegram bot that integrates with the
[SilverSMM24](https://silversmm24.com) API to browse, search, and place
social-media marketing orders — directly from Telegram.

---

## Features

| Command | Description |
|---------|-------------|
| `/sync` | Pull the full service catalogue from the API and cache it locally |
| `/services` | Paginated browse of all cached services grouped by category |
| `/find <keyword>` | Full-text search across service names and categories |
| `/balance` | Display current API wallet balance |
| `/status <order_id>` | Fetch live order status from the API |
| `/order` | Interactive FSM wizard to place a new order |
| `/cancel` | Abort the current FSM conversation at any step |

- **Owner-only** — all commands are restricted to a single `OWNER_ID`
- **Group-safe** — bot ignores unauthorized users in groups and DMs
- **Persistent** — services and order history stored in SQLite
- **Async** — fully async with `aiogram 3.x` and `aiohttp`

---

## Project Structure

```
project/
├── bot.py              ← Entry point; middleware & dispatcher setup
├── config.py           ← Env-var loading & validation
├── database.py         ← Async SQLite helpers (aiosqlite)
├── api.py              ← SilverSMM24 API client
├── handlers/
│   ├── admin.py        ← /sync /services /find /balance /status /cancel
│   └── order.py        ← /order FSM flow
├── keyboards/
│   └── inline.py       ← InlineKeyboardMarkup builders
├── states/
│   └── order.py        ← FSM state definitions
├── requirements.txt
├── .env.example        ← Template — copy to .env
└── README.md
```

---

## Setup

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd silversmm_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      # Linux / macOS
venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```env
BOT_TOKEN=7123456789:AAF...          # from @BotFather
OWNER_ID=123456789                   # your Telegram user-id (from @userinfobot)
SMM_API_KEY=your_silversmm24_key     # from the SilverSMM24 dashboard
```

Optional overrides (defaults shown):

```env
DATABASE_PATH=silversmm.db           # SQLite file path
PAGE_SIZE=8                          # Services per page
LOG_LEVEL=INFO                       # DEBUG | INFO | WARNING | ERROR
```

### 5. Run the bot

```bash
python bot.py
```

You should see:

```
2025-01-01 12:00:00 [INFO] __main__: Starting SilverSMM24 Bot (owner_id=123456789)…
2025-01-01 12:00:00 [INFO] database: Database initialised at 'silversmm.db'.
2025-01-01 12:00:00 [INFO] __main__: Bot is running. Press Ctrl-C to stop.
```

---

## Usage Walkthrough

### First run — sync services

```
/sync
```
→ Fetches all services from the API and caches them in SQLite.

### Browse services

```
/services
```
→ Paginated list grouped by category. Use ⬅️ / ➡️ to navigate.

### Search

```
/find instagram followers
```

### Place an order

```
/order
```
1. Tap a **category**
2. Tap a **service**
3. Paste the **target URL**
4. Enter the **quantity**
5. Review the summary and tap **✅ Confirm**

### Check an order

```
/status 23501
```

---

## Running as a System Service (Linux)

Create `/etc/systemd/system/silversmm-bot.service`:

```ini
[Unit]
Description=SilverSMM24 Telegram Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/opt/silversmm_bot
EnvironmentFile=/opt/silversmm_bot/.env
ExecStart=/opt/silversmm_bot/venv/bin/python bot.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now silversmm-bot
sudo journalctl -u silversmm-bot -f
```

---

## Security Notes

- **Never commit `.env`** — it is listed in `.gitignore` by default.
- The bot token and API key are only ever read from env-vars; they are
  not logged and never appear in responses.
- Only `OWNER_ID` can trigger any command. All other users receive
  `❌ You are not authorized to use this bot.` and no further processing
  occurs.

---

## License

MIT — use freely, modify as needed.
