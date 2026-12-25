# Запись на D&D

## Бот
1. Создай бота у @BotFather и возьми токен (BOT_TOKEN).
2. Напиши своему боту /start.
3. Открой https://api.telegram.org/bot<ТОКЕН>/getUpdates и найди "chat":{"id":...} — это CHAT_ID.

## Локальный запуск
    pip install -r requirements.txt
    export BOT_TOKEN=... CHAT_ID=...          # Linux/macOS
    $env:BOT_TOKEN="..."; $env:CHAT_ID="..."  # PowerShell
    uvicorn app:app --reload

Сайт: http://127.0.0.1:8000

## Деплой (Render)
1. Залей проект в GitHub (ветка main), включая папку .github.
2. На render.com: New → Web Service → твой репозиторий, язык Docker.
3. В Environment добавь BOT_TOKEN и CHAT_ID.
4. В настройках сервиса выключи Auto-Deploy и скопируй Deploy Hook.
5. GitHub → Settings → Secrets and variables → Actions → секрет RENDER_DEPLOY_HOOK.

Токен в код и репозиторий не клади.
