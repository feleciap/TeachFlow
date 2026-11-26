# TeachFlow frontend

Telegram Mini App на React + TypeScript + Vite. Работает и в обычном браузере: там вход только по почте.

## Как устроено

- `src/telegram.ts` — доступ к Telegram SDK (подключён в `index.html`).
- `src/api/client.ts` — запросы к backend, хранение токенов, автоматическое обновление токена при 401.
- `src/auth/` — вход: Telegram (автоматически) или почта.
- `src/screens/` — экраны: загрузка, вход, выбор роли, главная.
- `src/index.css` — цвета берутся из темы Telegram, запасные значения для браузера.

Порядок экранов: загрузка → вход (если не вошли) → выбор роли (один раз) → главная по роли.

## Запуск для разработки

1. Backend: скопируй `.env.example` из корня в `.env`, заполни `SECRET_KEY` и `BOT_TOKEN`, затем `docker compose up --build`.
2. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Открой `http://localhost:5173` в браузере: заработает вход по почте.
3. Чтобы открыть приложение из Telegram, нужен публичный HTTPS-адрес. Подними туннель на порт 5173
   (например, `cloudflared tunnel --url http://localhost:5173` или `npx localtunnel --port 5173`),
   впиши полученный адрес в `WEBAPP_URL` в `.env` и перезапусти бота: `docker compose restart bot`.

Запросы к backend идут через адрес `/api`, а Vite пересылает их на `localhost:8000`.
Поэтому туннель нужен только для frontend. Для продакшена задай `VITE_API_URL` (см. `.env.example`).
