# Telegram AI & Mini-CRM Bot

Telegram-бот для малого и среднего бизнеса (СТО, стоматология, ремонт техники, фитнес-студия) с AI-консультантом на базе Gemini API, базой заявок SQLite и выгрузкой отчётов в Excel (CSV).

Живое демо: [@kr\_auto\_demo\_2026\_bot](https://www.google.com/search?q=https%3A%2F%2Ft.me%2Fkr_auto_demo_2026_bot)  
Портфолио и тарифы: [gaggagag1111.github.io](https://www.google.com/search?q=https%3A%2F%2Fgaggagag1111.github.io)  
Связь с разработчиком: [@zahar\_bots\_dev](https://www.google.com/search?q=https%3A%2F%2Ft.me%2Fzahar_bots_dev)

## Возможности
- **Приём заявок за 2 шага** с передачей номера телефона в один клик и моментальным уведомлением администратора.
- **AI-консультант 24/7 (Gemini API)** — отвечает клиентам по настроенному прайсу и нише из `config.json`.
- **Mini-CRM на SQLite** — сохранение всех обращений, смена статусов (`Новая` / `В работе` / `Выполнено`) через inline-кнопки.
- **Аналитика и экспорт** — команды `/orders` (последние 15 заявок), `/stats` (сводка по статусам через `GROUP BY`), `/export` (готовый файл `orders.csv` для Excel).
- **Калькулятор по курсу НБУ** — пересчёт сумм в гривны по актуальному официальному курсу через API НБУ.

## Стек технологий
- Python 3
- `pyTelegramBotAPI`
- `requests`
- `sqlite3`
- Google Gemini API

## Быстрый запуск
1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. Задайте переменные окружения:
   ```bash
   export BOT_TOKEN="ваш_токен_от_BotFather"
   export GEMINI_KEY="ваш_ключ_Gemini_API"
   ```
3. Запустите бота:
   ```bash
   python main.py
   ```
4. В Telegram отправьте боту команду `/setadmin`, чтобы привязать свой чат для получения заявок и отчётов.
