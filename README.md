# Periodic Task Notifier Telegram Bot

Python Telegram Bot for periodic task notifications with Docker support, Proxy support, and hourly reminders until marked as Done.

## Features
- **Periodic Tasks**: Supports `day`, `week`, `month`, `year` intervals defined in `tasks.json`.
- **Hourly Reminders**: Sends a notification at the scheduled time and re-notifies every hour until the user clicks **Done** or until the day finishes.
- **Proxy Support**: Connects via HTTP/HTTPS/SOCKS5 proxy configured in `.env`.
- **Simple Deployment**: Containerized with Docker & Docker Compose.
- **Persistent State**: Retains completed state across restarts in `state.json`.

---

## Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Fill in `.env` with your Bot credentials and optional proxy settings:
   ```env
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ
   TELEGRAM_CHAT_ID=123456789
   
   # Optional: Proxy (http/https/socks5)
   HTTP_PROXY=socks5://proxy.example.com:1080
   HTTPS_PROXY=socks5://proxy.example.com:1080
   ```

3. Define tasks in `tasks.json`:
   ```json
   [
     {
       "id": "water_plants",
       "title": "Water Plants",
       "period_type": "day",
       "date": "*",
       "time": "09:00"
     },
     {
       "id": "weekly_sync",
       "title": "Weekly Team Review",
       "period_type": "week",
       "date": "1",
       "time": "10:00"
     },
     {
       "id": "monthly_report",
       "title": "Monthly Financial Report",
       "period_type": "month",
       "date": "1",
       "time": "11:00"
     },
     {
       "id": "annual_tax",
       "title": "Prepare Tax Documents",
       "period_type": "year",
       "date": "04-15",
       "time": "09:00"
     }
   ]
   ```

### Field Definitions:
- `period_type`: `day`, `week`, `month`, or `year`
- `date`:
  - `day`: `*`
  - `week`: Day of ISO week (`1` = Monday ... `7` = Sunday)
  - `month`: Day of month (`1` - `31`)
  - `year`: Month-Day (`MM-DD`, e.g. `04-15`)
- `time`: Scheduled trigger time in `HH:MM` format (24-hour).

---

## Deployment

### Create `tasks.json` file, edit as you need
```bash
cp tasks.test.json tasks.json
``` 

### Deploy using Docker Compose:
```bash
docker compose up -d --build
```

### View logs:
```bash
docker compose logs -f
```

### Stop container:
```bash
docker compose down
```
