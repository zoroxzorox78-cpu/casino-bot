
import os
import sqlite3
import random
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")

conn = sqlite3.connect("casino.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    coins INTEGER DEFAULT 1000,
    last_daily TEXT,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0
)
""")
conn.commit()

def get_user(uid):
    cursor.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    u = cursor.fetchone()
    if not u:
        cursor.execute("INSERT INTO users (user_id) VALUES (?)", (uid,))
        conn.commit()
        return (uid,1000,None,0,0)
    return u

def update_user(uid, coins, wins, losses):
    cursor.execute("UPDATE users SET coins=?, wins=?, losses=? WHERE user_id=?",
                   (coins, wins, losses, uid))
    conn.commit()

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎲 Dice", callback_data="dice"),
         InlineKeyboardButton("🎰 Slot", callback_data="slot")],
        [InlineKeyboardButton("🚀 Crash", callback_data="crash"),
         InlineKeyboardButton("💰 Wallet", callback_data="wallet")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="top"),
         InlineKeyboardButton("🎁 Daily", callback_data="daily")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user(update.effective_user.id)
    await update.message.reply_text(f"🎮 REAL CASINO SYSTEM\n💰 {user[1]} coins", reply_markup=menu())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    user = get_user(uid)

    if q.data == "wallet":
        await q.edit_message_text(f"💰 Coins: {user[1]}", reply_markup=menu())

    elif q.data == "daily":
        now = datetime.now()
        if user[2]:
            last = datetime.fromisoformat(user[2])
            if now - last < timedelta(hours=24):
                await q.answer("Already claimed", show_alert=True)
                return
        coins = user[1] + 500
        cursor.execute("UPDATE users SET coins=?, last_daily=? WHERE user_id=?",
                       (coins, now.isoformat(), uid))
        conn.commit()
        await q.edit_message_text(f"🎁 +500\n💰 {coins}", reply_markup=menu())

    elif q.data == "dice":
        dice = random.randint(1,6)
        if dice >= 4:
            coins = user[1] + 200
            wins = user[3] + 1
            losses = user[4]
            msg = "🎉 WIN"
        else:
            coins = user[1] - 100
            wins = user[3]
            losses = user[4] + 1
            msg = "😢 LOSE"
        update_user(uid, coins, wins, losses)
        await q.edit_message_text(f"{msg} 🎲 {dice}\n💰 {coins}", reply_markup=menu())

    elif q.data == "slot":
        symbols = ["🍒","🍋","🔔","💎","7️⃣"]
        roll = [random.choice(symbols) for _ in range(3)]
        if roll.count(roll[0]) == 3:
            coins = user[1] + 500
            msg = "🎰 JACKPOT"
        else:
            coins = user[1] - 100
            msg = "😢 LOSE"
        update_user(uid, coins, user[3], user[4])
        await q.edit_message_text(f"{' | '.join(roll)}\n{msg}\n💰 {coins}", reply_markup=menu())

    elif q.data == "crash":
        multi = round(random.uniform(1.1,5.0),2)
        await q.edit_message_text(f"🚀 Multiplier: {multi}x", reply_markup=menu())

    elif q.data == "top":
        cursor.execute("SELECT user_id, coins FROM users ORDER BY coins DESC LIMIT 5")
        data = cursor.fetchall()
        text="🏆 Leaderboard\n"
        for i,u in enumerate(data,1):
            text+=f"{i}. {u[0]} → {u[1]}\n"
        await q.edit_message_text(text, reply_markup=menu())

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(buttons))

app.run_polling()
