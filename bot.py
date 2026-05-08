import os
import json
import random
import logging
from datetime import datetime, time

from telegram import Update, BotCommand
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackContext, filters
)

# ================= CONFIG =================
BOT_TOKEN = os.getenv("BOT_TOKEN")
GROUP_ID = int(os.getenv("GROUP_ID"))

QUESTIONS_FILE = "questions.json"
SCORES_FILE = "scores.json"

# ================= DEFAULT QUESTIONS =================
DEFAULT_QUESTIONS = [
    {"id": 1, "subject": "GA", "text": "Who wrote Jana Gana Mana?", "options": ["Bankim", "Tagore", "Iqbal", "Nehru"], "correct": 1},
    {"id": 2, "subject": "Math", "text": "25% of 200?", "options": ["25", "50", "75", "100"], "correct": 1},
    {"id": 3, "subject": "Reasoning", "text": "2+2=?", "options": ["3", "4", "5", "6"], "correct": 1},
]

# ================= FILE =================
def load_questions():
    if os.path.exists(QUESTIONS_FILE):
        return json.load(open(QUESTIONS_FILE))
    json.dump(DEFAULT_QUESTIONS, open(QUESTIONS_FILE, "w"))
    return DEFAULT_QUESTIONS

def load_scores():
    if os.path.exists(SCORES_FILE):
        return json.load(open(SCORES_FILE))
    return {}

def save_scores(data):
    json.dump(data, open(SCORES_FILE, "w"))

# ================= BOT LOGIC =================
async def start(update: Update, context: CallbackContext):
    await update.message.reply_text("Bot Active ✅")

async def quiz(update: Update, context: CallbackContext):
    q = random.choice(load_questions())
    context.bot_data["current"] = q

    text = f"{q['text']}\n\n"
    for i, opt in enumerate(q["options"]):
        text += f"{i+1}. {opt}\n"

    await update.message.reply_text(text)

async def answer(update: Update, context: CallbackContext):
    q = context.bot_data.get("current")
    if not q:
        return

    ans = update.message.text.strip()
    if ans not in ["1", "2", "3", "4"]:
        return

    user = str(update.effective_user.id)
    scores = load_scores()

    if user not in scores:
        scores[user] = 0

    if int(ans)-1 == q["correct"]:
        scores[user] += 10
        await update.message.reply_text("✅ Correct +10")
    else:
        await update.message.reply_text(f"❌ Wrong. Ans: {q['options'][q['correct']]}")

    save_scores(scores)

async def leaderboard(context: CallbackContext):
    scores = load_scores()
    text = "🏆 Leaderboard\n\n"

    sorted_users = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    for i, (u, s) in enumerate(sorted_users[:10]):
        text += f"{i+1}. {u} - {s}\n"

    await context.bot.send_message(chat_id=GROUP_ID, text=text)

# ================= MAIN =================
def main():
    logging.basicConfig(level=logging.INFO)

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("quiz", quiz))
    app.add_handler(MessageHandler(filters.TEXT, answer))

    # Scheduler
    app.job_queue.run_repeating(lambda c: c.bot.send_message(GROUP_ID, "⏱ New Quiz! /quiz"), interval=600)
    app.job_queue.run_daily(leaderboard, time=time(hour=22, minute=0))

    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()