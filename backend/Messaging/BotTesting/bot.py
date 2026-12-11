import os
import uuid
import httpx
import asyncio
import secrets
import sys

from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

_BOT_DIR = Path(__file__).resolve().parent
load_dotenv(_BOT_DIR / ".env")
load_dotenv(_BOT_DIR.parents[1] / ".env")  # backend/.env
if str(_BOT_DIR) not in sys.path:
    sys.path.insert(0, str(_BOT_DIR))

from api_client import StageHubAPI
from email_sender import send_email_notification

_api: StageHubAPI | None = None


def get_api() -> StageHubAPI:
    global _api
    if _api is None:
        _api = StageHubAPI()
    return _api

# chat_id -> (email, code, expires_at)
pending_verifications: dict[int, tuple[str, str, datetime]] = {}

'''
    Command handler functions for the Telegram bot
'''
# Handles the /start command
async def start_command(update, context):
    if not context.args:
        await update.message.reply_text(
            "Welcome to StageHub! To link your account, send:\n"
            "/start your.email@example.com"
        )
        return

    email = context.args[0].strip().lower()
    chat_id = update.effective_chat.id
    code = secrets.token_hex(3).upper()  # 6-character code, e.g. "A3F9C2"
    expires_at = datetime.now() + timedelta(minutes=10)
    pending_verifications[chat_id] = (email, code, expires_at)

    # Printed in terminal so you can also test with fake @stagehub.com emails
    print(f"  -> [DEV] Verification code for {email}: {code}")

    email_body = (
        f"Your StageHub Telegram verification code is: {code}\n\n"
        f"Reply to the bot in Telegram with:\n/connect {code}\n\n"
        "This code expires in 10 minutes."
    )
    await asyncio.to_thread(
        send_email_notification,
        email,
        email_body,
        "StageHub Telegram Verification Code",
    )

    await update.message.reply_text(
        f"I sent a verification code to {email}.\n"
        "Check your inbox and reply with:\n"
        "/connect <CODE>"
    )


async def connect_command(update, context):
    if not context.args:
        await update.message.reply_text("Please send: /connect <CODE>")
        return

    chat_id = update.effective_chat.id
    typed_code = context.args[0].strip().upper()
    entry = pending_verifications.get(chat_id)

    if entry is None:
        await update.message.reply_text(
            "No pending verification found. Start with /start your.email@example.com first."
        )
        return

    email, expected_code, expires_at = entry
    if datetime.now() > expires_at:
        pending_verifications.pop(chat_id, None)
        await update.message.reply_text(
            "That code expired. Run /start your.email@example.com to get a new one."
        )
        return

    if typed_code != expected_code:
        await update.message.reply_text("Incorrect code. Double-check your email and try again.")
        return

    pending_verifications.pop(chat_id, None)  # consume so it's one-time use
    try:
        linked = await get_api().link_messaging(email, chat_id)
        await update.message.reply_text(
            f"Linked! Your Telegram is now connected to {linked['name']} ({linked['email']})."
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            await update.message.reply_text(
                f"Code verified, but I couldn't find a StageHub account for {email}."
            )
        else:
            await update.message.reply_text("Something went wrong linking your account.")

# Handles the /help command
async def help_command(update, context):
    await update.message.reply_text(
        "Use /start to start the bot.\n"
        "Here are the available commands:\n"
        "/start - Start the bot\n"
        "/help - Show this help message\n"
        "/rehearsal - Get information about the next rehearsal"
    )


# Handles the /nextRehearsal command
async def nextRehearsal(update, context):
    rehearsals = await get_api().get_rehearsals()
    now = datetime.now()

    upcoming = []
    for r in rehearsals:
        start_dt = datetime.fromisoformat(f"{r['date']}T{r['startTime']}")
        if start_dt >= now:
            upcoming.append((start_dt, r))

    if not upcoming:
        await update.message.reply_text("No upcoming rehearsals are scheduled.")
        return

    upcoming.sort(key=lambda item: item[0])
    _, nxt = upcoming[0]
    cast_list = ", ".join(c["performer"] for c in nxt["cast"]) or "TBD"

    await update.message.reply_text(
        f"Next rehearsal: {nxt['scene']}\n"
        f"Date: {nxt['date']} ({nxt['startTime']}–{nxt['endTime']})\n"
        f"Cast: {cast_list}"
    )


'''
    Functions to send messages via Telegram
'''
#Sends a message to a Telegram user by username.
async def send_telegram_message_with_username(username, message_text):
    chat_id = await get_telegram_chat_id(username)
    if chat_id:
        await send_telegram_message_with_chat_id(chat_id, message_text)
    else:
        print(f"  -> Cannot send message. Chat ID for username {username} not found.")

#Sends a message to a Telegram chat by chat ID.
async def send_telegram_message_with_chat_id(chat_id, message_text):
    token = os.environ["TELEGRAM_TOKEN"]
    app = ApplicationBuilder().token(token).build()
    
    try:
        await app.bot.send_message(chat_id=chat_id, text=message_text)
        print(f"  -> Telegram message sent successfully to chat ID {chat_id}!")
        
    except Exception as e:
        print(f"  -> Failed to send Telegram message to chat ID {chat_id}: {e}")

# Retrieves the chat ID for a given Telegram username.
async def get_telegram_chat_id(username):
    token = os.environ["TELEGRAM_TOKEN"]
    app = ApplicationBuilder().token(token).build()
    
    try:
        updates = await app.bot.get_updates()
        for update in updates:
            if update.message and update.message.from_user.username == username:
                return update.message.chat_id
        print(f"  -> No chat ID found for username {username}.")
        return None
        
    except Exception as e:
        print(f"  -> Failed to retrieve chat ID for username {username}: {e}")
        return None

# Handles incoming messages from users and responds
# Needs to be improved to handle different types of messages...?
async def handle_message(update, context):
    print(update)
    user = update.effective_user
    print(f"User {user.username} (ID: {user.id}, First Name: {user.first_name}, Last Name: {user.last_name}) sent a message: {update.message.text}")

    # Response to the user
    message_text = f"Hello {user.first_name}! You said: {update.message.text}"
    await update.message.reply_text(message_text)



# Tracks (rehearsal_id, member_id) pairs we already notified so we don't spam them
notified_late: set[tuple[str, str]] = set()

# Handles the /notify_late command and only allows managers and admins to use it
async def notify_late_command(update, context):
    """Find the next rehearsal and message everyone marked 'late' (managers/admins only)."""
    caller = await get_api().get_user_by_messaging_id(update.effective_chat.id)
    if caller is None:
        await update.message.reply_text(
            "Please link your StageHub account first with /start your.email@stagehub.com."
        )
        return

    if "attendance.edit" not in caller["permissions"]:
        await update.message.reply_text(
            "Only Stage Managers and Administrators can send late notifications."
        )
        return

    rehearsals = await get_api().get_rehearsals()
    if not rehearsals:
        await update.message.reply_text("No rehearsals found.")
        return

    rehearsal = rehearsals[0]
    sent, skipped = await send_late_rehearsal_notifications(context.bot, rehearsal)

    reply = f"Checked {rehearsal['scene']} ({rehearsal['date']}): sent {sent} late notification(s)."
    if skipped:
        reply += f"\nNot linked to Telegram yet: {', '.join(skipped)}"
    await update.message.reply_text(reply)

# Sends notifications to users who are late for a specific rehearsal
async def send_late_rehearsal_notifications(bot, rehearsal: dict) -> tuple[int, list[str]]:
    """Notify every performer marked 'late' for this rehearsal. Returns (sent_count, skipped_names)."""
    attendance = await get_api().get_rehearsal_attendance(uuid.UUID(rehearsal["id"]))
    if not attendance:
        return 0, []

    sent = 0
    skipped = []

    for person in attendance:
        if person["status"] != "late":
            continue

        chat_id = person.get("messagingId")
        if not chat_id:
            skipped.append(person["performer"])
            continue

        message_text = (
            f"Hi {person['performer']} — you are marked late for "
            f"{rehearsal['scene']} ({rehearsal['date']} at {rehearsal['startTime']}). "
            "Please check in with the stage manager!"
        )
        await bot.send_message(chat_id=chat_id, text=message_text)
        sent += 1

    return sent, skipped

# Check for late performers in rehearsals and notify them
async def check_late_rehearsals(bot):
    """Notify cast members who aren't marked 'present' 5+ minutes after rehearsal starts."""
    now = datetime.now()
    rehearsals = await get_api().get_rehearsals()

    for r in rehearsals:
        start_dt = datetime.fromisoformat(f"{r['date']}T{r['startTime']}")
        end_dt = datetime.fromisoformat(f"{r['date']}T{r['endTime']}")
        grace_dt = start_dt + timedelta(minutes=5)

        if not (grace_dt <= now <= end_dt):
            continue

        attendance = await get_api().get_rehearsal_attendance(r["id"])
        for person in attendance:
            if person["status"] not in ("not_marked", "late"):
                continue

            key = (r["id"], person["memberId"])
            chat_id = person.get("messagingId")
            if key in notified_late or not chat_id:
                continue

            message_text = (
                f"Hi {person['performer']} — rehearsal for {r['scene']} "
                f"started at {r['startTime']} and you haven't been marked present yet. "
                "Please check in with the stage manager!"
            )
            await bot.send_message(chat_id=chat_id, text=message_text)
            notified_late.add(key)
            print(f"  -> Auto-notified {person['performer']} for {r['scene']} (status: {person['status']})")


async def late_check_loop(app):
    """Run check_late_rehearsals every 60 seconds in the background."""
    while True:
        try:
            await check_late_rehearsals(app.bot)
        except Exception as e:
            print(f"Late check error: {e}")
        await asyncio.sleep(60)


async def on_startup(app):
    asyncio.create_task(late_check_loop(app))






'''
    Main function to run the Telegram bot
'''
def main():
    token = os.environ["TELEGRAM_TOKEN"]
    print("Telegram token loaded:", bool(token))

    app = ApplicationBuilder().token(token).post_init(on_startup).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("connect", connect_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("rehearsal", nextRehearsal))
    app.add_handler(CommandHandler("notify_late", notify_late_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()


if __name__ == "__main__":
    main()