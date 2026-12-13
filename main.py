import os
import csv
import json
import sqlite3
import requests
from datetime import datetime, timedelta
import telebot
from telebot import types

TOKEN = os.environ.get("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_KEY", "YOUR_GEMINI_API_KEY")
ADMIN_FILE = "admin_id.txt"
DB_FILE = "orders_v4.db"
CONFIG_FILE = "config.json"
bot = telebot.TeleBot(TOKEN)


def load_niches():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "СТО / Авто": "Ты вежливый менеджер автосервиса в Кривом Роге. Замена масла от 800 грн, диагностика 500 грн."
        }


NICHES = load_niches()


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            client_name TEXT,
            username TEXT,
            car_info TEXT,
            phone TEXT,
            status TEXT DEFAULT 'Новая'
        )
    """)
    conn.commit()
    conn.close()


def save_order(client_name, username, car_info, phone):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    now = datetime.now().strftime("%d.%m %H:%M")
    cur.execute(
        "INSERT INTO orders (created_at, client_name, username, car_info, phone, status) VALUES (?, ?, ?, ?, ?, ?)",
        (now, client_name, username, car_info, phone, "Новая")
    )
    order_id = cur.lastrowid
    conn.commit()
    conn.close()
    return order_id


def update_status(order_id, new_status):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    conn.close()


def get_last_orders(limit=15):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id, created_at, client_name, car_info, phone, status FROM orders ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return rows


def get_order_stats():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
    rows = cur.fetchall()
    conn.close()
    return rows


def export_csv(filename="orders.csv"):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id, created_at, client_name, username, car_info, phone, status FROM orders ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    with open(filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["ID", "Дата", "Имя", "Username", "Детали заявки", "Телефон", "Статус"])
        writer.writerows(rows)
    return len(rows)


def get_usd_rate():
    url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
    headers = {"User-Agent": "Mozilla/5.0"}
    data = requests.get(url, headers=headers, timeout=5).json()
    for item in data:
        if item["cc"] == "USD":
            return float(item["rate"])
    return None


def ask_ai_manager(niche, question):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    headers = {"x-goog-api-key": GEMINI_KEY}
    default_prompt = list(NICHES.values())[0]
    system_text = NICHES.get(niche, default_prompt)
    prompt = (
        f"{system_text} "
        "Отвечай коротко (2-4 предложения) на языке клиента, дай полезный совет без выдуманных скидок "
        "и в конце предложи нажать кнопку «Оставить заявку». "
        f"Вопрос клиента: {question}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=15).json()
        if "candidates" in res:
            return res["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        pass
    return "Сейчас менеджер занят, но вы можете нажать «Оставить заявку», и мы перезвоним за 10 минут."


def get_admin_id():
    if os.path.exists(ADMIN_FILE):
        with open(ADMIN_FILE, "r") as f:
            val = f.read().strip()
            if val.isdigit():
                return int(val)
    return None


def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("Оставить заявку", "Спросить ИИ-менеджера")
    markup.add("Узнать цены", "Калькулятор по курсу")
    markup.add("Контакты")
    return markup


def cancel_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("Отмена")
    return markup


def time_slots_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    today = datetime.now()
    for day in range(2):
        date_str = (today + timedelta(days=day)).strftime("%d.%m")
        markup.add(f"{date_str} (10:00)", f"{date_str} (14:00)", f"{date_str} (17:00)")
    markup.add("Любое время", "Отмена")
    return markup


def niche_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("СТО / Авто", "Стоматология")
    markup.add("Ремонт телефонов", "Фитнес-студия")
    markup.add("Отмена")
    return markup


def ai_cta_markup():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Оставить заявку", callback_data="quick_order"))
    return markup


def order_buttons(order_id):
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton("Взять в работу", callback_data=f"st_{order_id}_В работе")
    btn2 = types.InlineKeyboardButton("Выполнено", callback_data=f"st_{order_id}_Выполнено")
    markup.add(btn1, btn2)
    return markup


@bot.message_handler(commands=['setadmin'])
def set_admin(message):
    with open(ADMIN_FILE, "w") as f:
        f.write(str(message.chat.id))
    bot.send_message(message.chat.id, "Готово! Админка привязана. Доступны команды /orders, /stats и /export.")


@bot.message_handler(commands=['orders'])
def show_orders(message):
    admin_id = get_admin_id()
    if admin_id and message.chat.id != admin_id:
        return
    rows = get_last_orders(15)
    if not rows:
        bot.send_message(message.chat.id, "В базе пока нет ни одной заявки.")
        return
    lines = ["Последние заявки из базы:\n"]
    for row in rows:
        oid, dt, name, car, phone, status = row
        lines.append(f"#{oid} ({dt}) [{status}] | {name}\nДетали: {car}\nТел: {phone}\n")
    bot.send_message(message.chat.id, "\n".join(lines))


@bot.message_handler(commands=['stats'])
def show_stats(message):
    admin_id = get_admin_id()
    if admin_id and message.chat.id != admin_id:
        return
    rows = get_order_stats()
    if not rows:
        bot.send_message(message.chat.id, "В базе пока нет заявок для статистики.")
        return
    total_all = sum(count for _, count in rows)
    lines = [f"Статистика заявок (всего: {total_all}):"]
    for status, count in rows:
        lines.append(f"- {status}: {count}")
    bot.send_message(message.chat.id, "\n".join(lines))


@bot.message_handler(commands=['export'])
def send_export(message):
    admin_id = get_admin_id()
    if admin_id and message.chat.id != admin_id:
        return
    count = export_csv("orders.csv")
    with open("orders.csv", "rb") as f:
        bot.send_document(message.chat.id, f, caption=f"Выгрузка базы: {count} заявок (открывается в Excel).")


@bot.callback_query_handler(func=lambda call: call.data == "quick_order")
def handle_quick_order(call):
    bot.answer_callback_query(call.id)
    ask_car(call.message)


@bot.callback_query_handler(func=lambda call: call.data.startswith("st_"))
def handle_status(call):
    _, oid_str, new_status = call.data.split("_", 2)
    order_id = int(oid_str)
    update_status(order_id, new_status)
    base_text = call.message.text.split("\nСтатус:")[0]
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"{base_text}\nСтатус: {new_status}",
        reply_markup=order_buttons(order_id)
    )
    bot.answer_callback_query(call.id, f"Статус обновлен: {new_status}")


@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        "Добро пожаловать! Это демо-бот с AI-менеджером, записью по времени, базой и выгрузкой в Excel.\nВыберите действие ниже:",
        reply_markup=main_menu()
    )


@bot.message_handler(func=lambda m: m.text == "Узнать цены")
def prices(message):
    bot.send_message(
        message.chat.id,
        "Пример прайса (настраивается под любой бизнес):\n"
        "- СТО: замена масла от 800 грн, диагностика 500 грн\n"
        "- Стоматология: консультация 400 грн, чистка 1500 грн\n"
        "- Ремонт телефонов: батарея от 900 грн, чистка 500 грн\n"
        "- Фитнес: пробная тренировка 0 грн, абонемент 1400 грн",
        reply_markup=main_menu()
    )


@bot.message_handler(func=lambda m: m.text == "Контакты")
def contacts(message):
    bot.send_message(
        message.chat.id,
        "г. Кривой Рог, работаем ежедневно с 09:00 до 19:00.\nЗаказать такого же бота: @zahar_bots_dev",
        reply_markup=main_menu()
    )


@bot.message_handler(func=lambda m: m.text == "Спросить ИИ-менеджера")
def choose_niche_step(message):
    msg = bot.send_message(
        message.chat.id,
        "Выберите нишу бизнеса, чтобы протестировать ИИ-менеджера:",
        reply_markup=niche_menu()
    )
    bot.register_next_step_handler(msg, ask_ai_question_step)


def ask_ai_question_step(message):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Вернулись в главное меню.", reply_markup=main_menu())
        return
    niche = message.text if message.text in NICHES else "СТО / Авто"
    msg = bot.send_message(
        message.chat.id,
        f"Выбрана ниша: {niche}.\nНапишите любой вопрос клиента:",
        reply_markup=cancel_menu()
    )
    bot.register_next_step_handler(msg, answer_ai_step, niche)


def answer_ai_step(message, niche):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Вернулись в главное меню.", reply_markup=main_menu())
        return
    bot.send_chat_action(message.chat.id, "typing")
    reply = ask_ai_manager(niche, message.text or "Привет")
    bot.send_message(message.chat.id, reply, reply_markup=ai_cta_markup())
    bot.send_message(message.chat.id, "Выберите следующее действие:", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text == "Калькулятор по курсу")
def ask_usd(message):
    msg = bot.send_message(
        message.chat.id,
        "Введите сумму в долларах (например: 150) — пересчитаю в гривны по официальному курсу НБУ на сегодня:",
        reply_markup=cancel_menu()
    )
    bot.register_next_step_handler(msg, calc_usd)


def calc_usd(message):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Вернулись в главное меню.", reply_markup=main_menu())
        return
    try:
        usd = float(message.text.replace(",", ".").strip())
        rate = get_usd_rate()
        if rate:
            uah = round(usd * rate, 2)
            bot.send_message(
                message.chat.id,
                f"Курс НБУ сегодня: {rate:.2f} грн/$\n{usd} $ = {uah} грн",
                reply_markup=main_menu()
            )
        else:
            bot.send_message(message.chat.id, "Не удалось получить курс НБУ.", reply_markup=main_menu())
    except Exception:
        bot.send_message(message.chat.id, "Нужно ввести только число, например 150.", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text in ("Оставить заявку", "Записаться на ремонт"))
def ask_car(message):
    msg = bot.send_message(
        message.chat.id,
        "Шаг 1 из 3. Напишите, какая услуга вас интересует:",
        reply_markup=cancel_menu()
    )
    bot.register_next_step_handler(msg, ask_time)


def ask_time(message):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Оформление заявки отменено.", reply_markup=main_menu())
        return
    car_info = message.text or "Не указано"
    msg = bot.send_message(
        message.chat.id,
        "Шаг 2 из 3. Выберите удобную дату и время (или напишите свой вариант):",
        reply_markup=time_slots_menu()
    )
    bot.register_next_step_handler(msg, ask_phone, car_info)


def ask_phone(message, car_info):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Оформление заявки отменено.", reply_markup=main_menu())
        return
    chosen_time = message.text or "Любое время"
    full_info = f"{car_info} | Время: {chosen_time}"
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    btn = types.KeyboardButton("Отправить свой номер", request_contact=True)
    markup.add(btn)
    markup.add("Отмена")
    msg = bot.send_message(
        message.chat.id,
        "Шаг 3 из 3. Нажмите кнопку ниже, чтобы передать ваш номер телефона:",
        reply_markup=markup
    )
    bot.register_next_step_handler(msg, finish_order, full_info)


def finish_order(message, car_info):
    if message.text == "Отмена":
        bot.send_message(message.chat.id, "Оформление заявки отменено.", reply_markup=main_menu())
        return
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text or "Не указан"

    user = message.from_user
    username = f"@{user.username}" if user.username else "без username"
    order_id = save_order(user.first_name, username, car_info, phone)

    admin_text = (
        f"НОВАЯ ЗАЯВКА #{order_id}\n"
        f"Клиент: {user.first_name} ({username})\n"
        f"Детали: {car_info}\n"
        f"Телефон: {phone}\n"
        f"Статус: Новая"
    )
    admin_id = get_admin_id()
    if admin_id:
        bot.send_message(admin_id, admin_text, reply_markup=order_buttons(order_id))

    bot.send_message(
        message.chat.id,
        "Заявка принята! Менеджер уже получил ваш номер и скоро перезвонит.",
        reply_markup=main_menu()
    )


init_db()
bot.infinity_polling()