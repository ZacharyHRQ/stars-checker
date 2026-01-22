# STARS Vacancy Checker Bot

Monitors NTU STARS course indexes for vacancies and alerts when slots open up.

## Quick Start with Docker (Recommended)

```bash
cd stars_checker

# Configure credentials
cp env.example .env
# Edit .env with your NTU username and password

# Build and run
docker compose up -d

# View logs
docker compose logs -f

# Stop
docker compose down
```

## Manual Setup (Without Docker)

1. **Install Python 3.8+**

2. **Install dependencies:**
   ```bash
   cd stars_checker
   pip install -r requirements.txt
   ```

3. **Configure credentials:**
   ```bash
   cp env.example .env
   ```
   Edit `.env` and fill in your NTU username and password.

4. **Run the bot:**
   ```bash
   python main.py
   ```

## Configuration

Edit `config.py` or use environment variables in `.env`:

| Setting | Env Variable | Default | Description |
|---------|--------------|---------|-------------|
| `TARGET_INDEXES` | `STARS_TARGET_INDEXES` | 860049-860052 | Comma-separated index numbers |
| `POLL_INTERVAL_SECONDS` | `STARS_POLL_INTERVAL` | 60 | Seconds between checks |
| `HEADLESS` | `STARS_HEADLESS` | true | Run browser invisibly |
| `INDEX_PAGE_URL` | `STARS_INDEX_PAGE_URL` | None | Direct URL to index page |
| `CC0006_CODE` | - | CC0006 | Course code to search |

Example `.env` with overrides:
```bash
NTU_USERNAME=myuser
NTU_PASSWORD=mypassword
STARS_TARGET_INDEXES=860049,860050
STARS_POLL_INTERVAL=30
```

## First Run Tips

1. **Set `HEADLESS = False`** in `config.py` for the first run to watch the browser and debug any issues.

2. **Copy the index page URL:** Once you manually navigate to the CC0006 index list page, copy that URL and set it as `INDEX_PAGE_URL` in `config.py` for faster checks.

3. **Adjust selectors:** The scraper uses generic selectors that should work with most table formats. If it doesn't find data, check the debug output and adjust `scraper.py` accordingly.

## Project Structure

```
stars_checker/
├── config.py           # URLs, target indexes, polling interval
├── login.py            # Browser init + LDAP authentication
├── navigator.py        # Navigate to CC0006 index page
├── scraper.py          # Parse vacancy table
├── main.py             # Main loop orchestrator
├── .env                # Your credentials (gitignored)
├── env.example         # Credential template
├── requirements.txt    # Python dependencies
├── Dockerfile          # Docker image definition
├── docker-compose.yml  # Docker Compose config
└── README.md           # This file
```

## Adding Notifications (Phase 2)

To add Telegram notifications, create `notify.py`:

```python
import requests

TELEGRAM_BOT_TOKEN = "your_bot_token"
TELEGRAM_CHAT_ID = "your_chat_id"

def notify_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": message})
```

Then call `notify_telegram()` in the `_alert_vacancy()` function in `main.py`.

## Troubleshooting

- **Login fails:** Check your credentials in `.env`. Use your NTU network username (not email) and password.
- **No table found:** The page structure may have changed. Set `HEADLESS = False` and inspect the page manually.
- **Session expires:** The bot will automatically attempt to re-login after 3 consecutive errors.
- **Domain issues:** The bot selects "STUDENT" domain by default. If you're NIE student, you may need to modify `login.py`.

## Disclaimer

This tool is for personal educational use. Be respectful of NTU systems and don't poll too frequently.
