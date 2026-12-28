import asyncio
import logging
from datetime import datetime, date, timedelta
from typing import Dict, Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    PROXY_URL,
    TASKS_FILE,
    STATE_FILE,
)
from storage import load_tasks, load_state, save_state
from scheduler import is_task_due_today, get_task_trigger_datetime

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# In-memory reference to state
app_state: Dict[str, Any] = {}

def get_today_str() -> str:
    return date.today().isoformat()

def clean_expired_state():
    """Removes active notification states from past days since current date has finished."""
    today_str = get_today_str()
    active_keys = list(app_state.keys())
    changed = False

    for key in active_keys:
        if isinstance(app_state[key], dict):
            task_date = app_state[key].get("date")
            if task_date and task_date != today_str:
                logger.info(f"Removing expired active notification state for key: {key} (date: {task_date})")
                del app_state[key]
                changed = True

    if changed:
        save_state(STATE_FILE, app_state)

async def check_and_notify_tasks(context: ContextTypes.DEFAULT_TYPE):
    """Periodic job running every minute to check tasks due for notification."""
    now = datetime.now()
    today_date = now.date()
    today_str = today_date.isoformat()

    clean_expired_state()
    tasks = load_tasks(TASKS_FILE)

    for task in tasks:
        task_id = task.get("id")
        title = task.get("title", "Periodic Task")
        
        if not task_id:
            continue

        if not is_task_due_today(task, today_date):
            continue

        trigger_dt = get_task_trigger_datetime(task, today_date)

        # Check if the trigger time for today has arrived
        if now >= trigger_dt:
            state_key = f"{task_id}_{today_str}"
            task_state = app_state.get(state_key, {})

            # If user already clicked Done, skip
            if task_state.get("done", False):
                continue

            last_sent_str = task_state.get("last_sent")
            should_send = False

            if not last_sent_str:
                # First time notification today
                should_send = True
            else:
                # Check if 1 hour (3600 seconds) passed since last notification
                last_sent_dt = datetime.fromisoformat(last_sent_str)
                if (now - last_sent_dt) >= timedelta(hours=1):
                    should_send = True

            if should_send:
                keyboard = [
                    [InlineKeyboardButton("✅ Done", callback_data=f"done:{state_key}")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)

                message_text = (
                    f"⏰ *Task Reminder*\n\n"
                    f"📌 *Title:* {title}\n"
                    f"📅 *Date:* {today_str}\n"
                    f"🕒 *Scheduled Time:* {task.get('time')}\n\n"
                    f"Please click *Done* to confirm completion."
                )

                try:
                    target_chat_id = TELEGRAM_CHAT_ID or context.job.chat_id
                    sent_msg = await context.bot.send_message(
                        chat_id=target_chat_id,
                        text=message_text,
                        parse_mode="Markdown",
                        reply_markup=reply_markup,
                    )

                    app_state[state_key] = {
                        "task_id": task_id,
                        "date": today_str,
                        "done": False,
                        "last_sent": now.isoformat(),
                        "last_message_id": sent_msg.message_id,
                    }
                    save_state(STATE_FILE, app_state)
                    logger.info(f"Notification sent for task {task_id} (state_key: {state_key})")

                except Exception as e:
                    logger.error(f"Failed to send notification for task {task_id}: {e}")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles 'Done' button clicks from notification inline keyboards.

    Persistence happens *before* any Telegram API call: ``query.answer()``
    can raise (PoolTimeout/TimedOut/BadRequest for an expired query, slow
    proxy, ...), and if it runs first the handler aborts and the task is
    never marked as done. Answering and editing the message are
    best-effort UI feedback only.
    """
    query = update.callback_query
    data = query.data or ""

    if data.startswith("done:"):
        state_key = data.split("done:", 1)[1]
        task_state = app_state.get(state_key)

        if task_state is None:
            logger.warning(
                "Done clicked for unknown state_key %r (callback id %s); "
                "nothing to mark", state_key, getattr(query, "id", None),
            )
        elif task_state.get("done"):
            logger.info("Done already recorded for state_key %r", state_key)
        else:
            task_state["done"] = True
            task_state["done_at"] = datetime.now().isoformat()
            if not save_state(STATE_FILE, app_state):
                logger.error(
                    "Failed to persist done state for state_key %r", state_key
                )
            else:
                logger.info("Marked task as done: %s", state_key)

    try:
        await query.answer()
    except Exception as e:
        logger.warning("Failed to answer callback query %r: %s",
                       getattr(query, "id", None), e)

    if data.startswith("done:"):
        try:
            await query.edit_message_text(
                text=f"{query.message.text}\n\n✅ *STATUS:* Marked as Done!",
                parse_mode="Markdown",
            )
        except Exception as e:
            logger.warning("Failed to edit message upon completion: %s", e)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Log unhandled handler errors instead of silently dropping them."""
    logger.exception("Unhandled error in handler", exc_info=context.error)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Simple /start command handler."""
    await update.message.reply_text(
        "👋 Hello! I am your Periodic Task Notifier Bot.\n"
        "I will send you reminders for your periodic tasks until you mark them as Done."
    )


def main():
    global app_state
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN is not set in environment or .env file.")
        return

    if not TELEGRAM_CHAT_ID:
        logger.warning("TELEGRAM_CHAT_ID is not set in environment or .env file.")

    # Load persistent state
    app_state = load_state(STATE_FILE)

    # Initialize Bot Application with optional proxy
    builder = Application.builder().token(TELEGRAM_BOT_TOKEN)

    if PROXY_URL:
        logger.info(f"Using proxy for Telegram Bot: {PROXY_URL}")
        # Standardize http:// prefix for HTTP proxies connecting over CONNECT tunnel
        proxy_address = PROXY_URL
        if proxy_address.startswith("https://"):
            proxy_address = "http://" + proxy_address[8:]

        builder.proxy(proxy_address).get_updates_proxy(proxy_address)

    # Increase network request timeout to handle proxy handshake latency.
    # get_updates uses a separate HTTPXRequest, so its timeouts/pool must be
    # set explicitly: get_updates_read_timeout must exceed the long-poll
    # timeout (30s) and get_updates_pool_timeout must allow the cleanup
    # request to wait for the previous long-poll connection to be freed
    # instead of failing with PoolTimeout on shutdown.
    builder.connect_timeout(30.0).read_timeout(30.0).write_timeout(30.0).pool_timeout(30.0)
    builder.get_updates_connect_timeout(30.0).get_updates_read_timeout(60.0)
    builder.get_updates_write_timeout(30.0).get_updates_pool_timeout(30.0)
    builder.connection_pool_size(32).get_updates_connection_pool_size(1)

    app = builder.build()

    # Add Command & Callback handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_error_handler(error_handler)

    # Job Queue for scheduled checks
    job_queue = app.job_queue
    job_queue.run_repeating(check_and_notify_tasks, interval=60, first=5)

    logger.info("Starting Telegram Periodic Task Notifier Bot...")
    app.run_polling()


if __name__ == "__main__":
    main()
