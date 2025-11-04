import logging
import sqlite3
import os
from datetime import datetime
from difflib import SequenceMatcher
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфігурація
BOT_TOKEN = "6703260512:AAGmFdWviffCdKCjLzf0uvDGNf5dyrVxfvo"  # Замініть на свій токен
DATABASE_NAME = 'telegram_bot.db'

# Ініціалізація бази даних
def init_db():
    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.cursor()
        # Створюємо таблицю для повідомлень, якщо вона не існує
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            text TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        conn.commit()

# Ініціалізуємо базу даних при імпорті
init_db()

def is_similar(text1, text2, threshold=0.8):
    """Перевіряє схожість двох текстів"""
    return SequenceMatcher(None, text1.lower(), text2.lower()).ratio() >= threshold

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /start"""
    try:
        user = update.effective_user
        await update.message.reply_text(
            f"👋 Вітаю, {user.first_name}!\n"
            "Надішліть мені повідомлення, і я збережу його. "
            "Якщо ви надішлете щось схоже на попереднє, я повідомлю вас про це!"
        )
    except Exception as e:
        logger.error(f"Помилка в команді /start: {e}")
        await update.message.reply_text("❌ Виникла помилка. Спробуйте пізніше.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробляє всі текстурні повідомлення"""
    if not update.message or not update.message.text:
        return

    try:
        user = update.effective_user
        text = update.message.text.strip()

        # Отримуємо всі попередні повідомлення користувача
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT text FROM messages WHERE user_id = ?',
                (user.id,)
            )
            user_messages = cursor.fetchall()

            # Перевіряємо на схожість з існуючими повідомленнями
            for msg in user_messages:
                if is_similar(text, msg[0]):
                    await update.message.reply_text("ℹ️ Ти вже надсилав(ла) подібне повідомлення.")
                    return

            # Зберігаємо нове повідомлення
            cursor.execute(
                '''
                INSERT INTO messages (user_id, username, text, timestamp)
                VALUES (?, ?, ?, ?)
                ''',
                (user.id, user.username or user.full_name, text, datetime.now())
            )
            conn.commit()

        await update.message.reply_text("✅ Круто, нове повідомлення!")

    except Exception as e:
        logger.error(f"Помилка при обробці повідомлення: {e}")
        await update.message.reply_text("❌ Не вдалося обробити повідомлення.")

def main():
    try:
        # Перевіряємо, чи існує файл бази даних
        if not os.path.exists(DATABASE_NAME):
            init_db()
            logger.info("Створено нову базу даних")

        # Створюємо додаток
        app = ApplicationBuilder().token(BOT_TOKEN).build()

        # Додаємо обробники
        app.add_handler(CommandHandler("start", start))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

        # Запускаємо бота
        logger.info("Бот запускається...")
        print("✅ Бот запущений. Натисніть Ctrl+C для зупинки.")
        app.run_polling()

    except Exception as e:
        logger.critical(f"Критична помилка: {e}")
        print(f"❌ Помилка при запуску бота: {e}")
if __name__ == "__main__":
    main()