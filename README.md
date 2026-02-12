# vk_parser

Парсер постов из Telegram в группу ВКонтакте. Новые сообщения из канала/группы (где бот — админ) автоматически публикуются на стену группы ВК.

## Как устроено

- Telegram Bot API: бот получает обновления (`getUpdates`), фильтр по чату по `TELEGRAM_CHAT_ID`.
- VK API: публикация текста и фото на стену группы по `VK_ACCESS_TOKEN` и `VK_GROUP_ID`.
- Состояние хранится в `state.json` (последний обработанный `update_id`), дубликаты не постим.

## Запуск

1. Скопировать `.env.example` в `.env` и заполнить:
   - `TELEGRAM_BOT_TOKEN` — токен бота от @BotFather.
   - `TELEGRAM_CHAT_ID` — id канала/группы (опционально).
   - `VK_ACCESS_TOKEN`, `VK_GROUP_ID` — доступ к группе ВК.

2. Добавить бота в канал/группу Telegram как администратора.

3. Установить зависимости и запустить:
   ```bash
   pip install -r requirements.txt
   python read_updates.py
   ```

4. Сборка exe (опционально):
   ```bash
   pip install pyinstaller
   python -m PyInstaller --onefile --name vk_parser read_updates.py
   ```
   Exe будет в `dist/`. Рядом с exe положить `.env` для автозапуска по расписанию.

## Технологии

- Python 3
- python-dotenv, vk_api
- Telegram Bot API, VK API
