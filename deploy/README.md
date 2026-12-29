# Запуск TeachFlow на сервере (для новичка)

## 1. Что купить
1. **Сервер (VPS)** в России: Ubuntu 22.04/24.04, 2 CPU, 4 ГБ памяти, 40+ ГБ диска (Timeweb, Selectel, Beget, reg.ru и др.). Нужен IP-адрес.
2. **Домен** (.ru ~200–300 ₽/год) у любого регистратора.
3. **Почта для писем** (коды входа): Яндекс 360 для домена или Unisender/Mailganer. Нужны SMTP-данные.

## 2. Домен
В настройках DNS домена создайте запись **A**: имя `@` → IP вашего сервера. (Для `www` — вторая запись A с тем же IP.)
Подождите 5–30 минут. Проверка: `ping ваш-домен` показывает IP сервера.

## 3. Подготовка сервера
Подключитесь: `ssh root@IP-СЕРВЕРА`, затем:
```
apt update && apt install -y docker.io docker-compose-v2 git ufw
ufw allow 22 && ufw allow 80 && ufw allow 443 && ufw --force enable
```
Порты 5432 и 6379 наружу не открываются (в боевом compose их нет).

## 4. Код и настройки
```
git clone https://github.com/feleciap/TeachFlow.git && cd TeachFlow
git checkout frontend-auth-email   # пока изменения не в main
cp .env.production.example .env
nano .env                          # заполните DOMAIN, SECRET_KEY, BOT_TOKEN, BOT_USERNAME, DB_PASSWORD, SMTP_*
```
Если репозиторий лежит не в корне (папка `src`), перейдите туда, где `docker-compose.prod.yml`.

## 5. Запуск
```
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
curl https://ВАШ-ДОМЕН/api/health      # {"status":"ok"}
```
Сертификат HTTPS Caddy получает сам (нужно, чтобы DNS уже указывал на сервер, а порты 80/443 были открыты).
Логи: `docker compose -f docker-compose.prod.yml logs -f app` (или `web`, `bot`).

## 6. Telegram (исправление «не работает»)
Причина обычно в том, что у бота остался старый временный адрес (trycloudflare). Теперь:
1. В `.env` стоит `WEBAPP_URL=https://ваш-домен`. Бот при каждом запуске сам ставит кнопку меню на этот адрес.
2. В @BotFather: `/mybots` → ваш бот → **Bot Settings → Domain** (или команда `/setdomain`) → укажите `ваш-домен`.
3. В @BotFather: **Bot Settings → Menu Button** можно не трогать (ставится автоматически).
4. Откройте бота, нажмите `/start` → «Открыть TeachFlow».
После смены `.env`: `docker compose -f docker-compose.prod.yml up -d`.

## 7. Обновление версии
```
git pull
docker compose -f docker-compose.prod.yml up -d --build
```
Миграции базы применяются сами, данные сохраняются.

## 8. Резервные копии
Сервис `backup` раз в сутки кладёт в папку `backups/` файлы `db_*.dump` и `materials_*.tar.gz` (хранятся 14 дней).
**Важно:** копии на том же сервере не спасут, если сервер пропадёт. Раз в день копируйте их на другой компьютер или в облако, например на своём компьютере:
```
scp -r root@IP-СЕРВЕРА:~/TeachFlow/backups ./teachflow-backups
```
Восстановление базы (на новом сервере после запуска):
```
docker compose -f docker-compose.prod.yml stop app bot
cat backups/db_ДАТА.dump | docker compose -f docker-compose.prod.yml exec -T db pg_restore -U $DB_USER -d $DB_NAME --clean --if-exists
docker compose -f docker-compose.prod.yml start app bot
```
Материалы: `docker compose -f docker-compose.prod.yml run --rm -v $PWD/backups:/b app sh -c "tar -xzf /b/materials_ДАТА.tar.gz -C /data/materials"`.
**Проверьте восстановление хотя бы один раз**, пока данных мало.

## 9. Персональные данные
Откройте `frontend/public/privacy.html`, заполните жёлтые поля и покажите юристу. Для работы с данными россиян сервер должен быть в России (ФЗ-152). Возможно, понадобится уведомить Роскомнадзор как оператора — уточните у юриста.

## 10. Мониторинг
Бесплатно: UptimeRobot (проверка `https://ваш-домен/api/health` раз в 5 минут, сообщение в Telegram/почту при падении).
