import telebot
import requests
import os
import time
from dotenv import load_dotenv

# Run within a loop to ensure server survival if Telegram goes down or bot crashes.
load_dotenv()
token = os.getenv("BOT_TOKEN", "DUMMY_TOKEN_PLEASE_REPLACE")
bot = telebot.TeleBot(token)

API_BASE = "http://localhost:8000/api"

print("--- AI-Zavuch Telegram Bot Started ---")
print("Listening for messages... (Press CTRL+C to quit)")

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Привет, Учитель! Я ИИ-Бот школьного расписания. Напиши мне явку (например: '7А - 25 на месте, 2 болеют') или сообщи об инциденте.")

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    text = message.text.lower()
    
    # Simple Intent Classification directly in Bot router or pushed to Fast API
    if "явк" in text or "боле" in text or "класс" in text:
        bot.reply_to(message, "⏳ Анализирую явку...")
        # Send to Attendance router
        payload = {"text": message.text, "class_name": "Авто-определение"}
        try:
            res = requests.post(f"{API_BASE}/attendance/parse", json=payload)
            if res.status_code == 200:
                data = res.json()
                if data.get("success"):
                    parsed = data["parsed"]
                    reply = f"✅ Явка принята.\nПрисутствует: {parsed.get('present')}\nОтсутствует: {parsed.get('absent')}"
                    bot.reply_to(message, reply)
                else:
                    bot.reply_to(message, "❌ Ошибка парсинга или блокировка AgentGuard.")
        except Exception as e:
            bot.reply_to(message, "Сервер недоступен.")
            
    elif "замен" in text or "заболел" in text:
        bot.reply_to(message, "⏳ Формирую заявку на замену для завуча...")
        payload = {"teacher_name": message.text} # Roughly send text
        try:
            res = requests.post(f"{API_BASE}/substitution/teacher-absent", json=payload)
            if res.status_code == 200:
                bot.reply_to(message, "✅ Свободный учитель предложен. Ожидается подтверждение директора (L2).")
        except:
             bot.reply_to(message, "Сервер недоступен.")
             
    else:
        bot.reply_to(message, "⏳ Детектирую инцидент...")
        payload = {"text": message.text}
        try:
            res = requests.post(f"{API_BASE}/incidents/detect", json=payload)
            bot.reply_to(message, "Инцидент обработан и назначен. Завуч увидит его на дашборде!")
        except Exception as e:
            bot.reply_to(message, "Ошибка связи с Бэкендом.")

# Wrapper to keep bot alive independent of momentary connection issues
def spin_bot():
    while True:
        try:
            bot.polling(none_stop=True, interval=1, timeout=20)
        except Exception as e:
            print(f"Bot offline due to error: {e}. Reconnecting in 5s...")
            time.sleep(5)

if __name__ == "__main__":
    # If using dummy token, just emulate a warning
    if token == "DUMMY_TOKEN_PLEASE_REPLACE":
        print("[WARNING] You must set BOT_TOKEN in your .env file to actually connect to telegram.")
    spin_bot()
