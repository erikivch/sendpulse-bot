from fastapi import FastAPI, Request
import sqlite3

app = FastAPI()

# ЦЕНЫ В МАГАЗИНЕ
PRICES = {
    "unmute": 30,     # Размут
    "unwarn": 15,     # -Варн
    "gift15": 150,    # Подарок 15⭐
    "gift25": 250     # Подарок 25⭐
}

def db():
    return sqlite3.connect("db.sqlite")

def init_user(cur, tg, username):
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        telegram_id INTEGER PRIMARY KEY,
        username TEXT,
        balance INTEGER DEFAULT 0
    )
    """)
    cur.execute(
        "INSERT OR IGNORE INTO users VALUES (?, ?, 0)",
        (tg, username)
    )

@app.post("/webhook")
async def webhook(req: Request):
    data = await req.json()

    tg = data["contact"]["telegram_id"]
    username = data["contact"].get("username", "")
    text = data["message"].get("text", "")

    con = db()
    cur = con.cursor()

    init_user(cur, tg, username)
    con.commit()

    cur.execute("SELECT balance FROM users WHERE telegram_id=?", (tg,))
    balance = cur.fetchone()[0]

    # ===== МАГАЗИН =====
    if text == "🛒 Магазин":
        return {
            "messages": [{
                "type": "text",
                "text": f"🛒 Магазин\nВаш баланс: {balance}⭐",
                "buttons": {
                    "inline": [
                        [
                            {"text": "🔓 Размут (30⭐)", "callback_data": "buy_unmute"}
                        ],
                        [
                            {"text": "⚠️ -Варн (15⭐)", "callback_data": "buy_unwarn"}
                        ],
                        [
                            {"text": "🎁 Подарок 15⭐ (150⭐)", "callback_data": "buy_gift15"}
                        ],
                        [
                            {"text": "🎁 Подарок 25⭐ (250⭐)", "callback_data": "buy_gift25"}
                        ]
                    ]
                }
            }]
        }

    # ===== ПОКУПКА =====
    if text.startswith("buy_"):
        item = text.replace("buy_", "")
        price = PRICES.get(item)

        if price is None:
            reply = "❌ Товар не найден"
        elif balance < price:
            reply = f"❌ Недостаточно средств\nНужно: {price}⭐\nУ вас: {balance}⭐"
        else:
            cur.execute(
                "UPDATE users SET balance = balance - ? WHERE telegram_id=?",
                (price, tg)
            )
            con.commit()
            reply = (
                "✅ Покупка успешна!\n"
                f"Списано: {price}⭐\n"
                f"Остаток: {balance - price}⭐"
            )

        return {
            "messages": [{
                "type": "text",
                "text": reply
            }]
        }

    # ===== КОМАНДЫ =====
    if text == "/give":
        cur.execute(
            "UPDATE users SET balance = balance + 50 WHERE telegram_id=?",
            (tg,)
        )
        con.commit()
        reply = "💰 Начислено 50⭐"

    elif text == "/balance":
        reply = f"💳 Ваш баланс: {balance}⭐"

    else:
        reply = "Нажмите 🛒 Магазин или введите /balance"

    return {
        "messages": [{
            "type": "text",
            "text": reply
        }]
    }
