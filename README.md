# Мировое рабочее движение — Telegram Mini App

Готовый к публикации репозиторий: еженедельник открывается как Telegram Mini App по ссылке
`https://t.me/<bot>?startapp`, отдельные выпуски — по `?startapp=<slug>`, статьи — по `?startapp=<slug>~eventN`.

Всё статическое: ни сервера, ни базы, ни сборки. Подходит для бесплатного GitHub Pages.

## Структура

```
index.html            точка входа Mini App: читает startapp, отдаёт последний выпуск
archive.html          архив выпусков (читает issues/index.json)
issues/index.json     каталог выпусков: номер, период, счётчики, файл
issues/2026-11-28.html  выпуск № 02 (23–28 ноября 2026)
assets/config.js      имя бота для ссылок вида t.me/<bot>?startapp=…
assets/tg.js          Telegram SDK: тема, BackButton, startapp-роутинг, «Поделиться»
assets/tg.css         тёмная тема (включается по colorScheme Telegram) и стили кнопок
assets/hub.css        оформление входной страницы и архива
tools/publish_issue.py  публикация нового выпуска
```

## Локальный просмотр

```bash
cd labor-review
python -m http.server 8777
# открыть http://127.0.0.1:8777/
```

Сервер обязателен: `archive.html` и роутер читают `issues/index.json` через `fetch`, а на `file://` это запрещено CORS.

## Публикация на GitHub Pages

1. Создайте публичный репозиторий, например `test_tg` (текущий адрес — `daniilchaniia/test_tg`).
2. Загрузите содержимое этой папки в корень (`index.html` должен лежать в корне, не в подпапке).
3. **Settings → Pages → Build and deployment**: Source `Deploy from a branch`, Branch `main`, папка `/ (root)`, **Save**.
4. Через 1–2 минуты сайт откроется по адресу `https://<username>.github.io/<repo>/` — для текущего репозитория `https://daniilchaniia.github.io/test_tg/`.

Проверьте: корень должен перекинуть на `issues/2026-11-28.html`, `/archive.html` — показать список.

## Бот и Mini App

1. `@BotFather` → `/newbot` → имя и username (например `labour_test_bot`) → получите токен.
   **Токен не нужен для самого журнала** и не должен попадать в репозиторий.
2. `@BotFather` → `/mybots` → выбрать бота → **Bot Settings → Configure Mini App → Enable Mini App**
   → вставить `https://daniilchaniia.github.io/test_tg/`.
3. Готовая ссылка запуска: `https://t.me/labour_test_bot?startapp`.

Отдельный сервер для бота не требуется, пока не нужна автоматическая публикация постов.
В `assets/config.js` пропишите фактический `botUsername` — от него зависят ссылки
«Ссылка для канала» в архиве и ссылки «Поделиться».

## Пост в канале

**Вариант A (вручную).** Текст анонса + ссылка на выпуск:
`https://t.me/labour_test_bot?startapp=2026-11-28`

**Вариант B (через Bot API).** Бот должен быть админом канала с правом публикации.
Токен в чат не вставляйте: положите его в файл `.token` в корне репозитория (он в `.gitignore`)
или в переменную окружения `TELEGRAM_BOT_TOKEN`.

```bash
python tools/post_issue.py --chat @testforbotlabour --slug 2026-11-28 --dry-run   # показать payload
python tools/post_issue.py --chat @testforbotlabour --slug 2026-11-28             # опубликовать
```

Скрипт сам берёт номер, период и счётчики из `issues/index.json`, ставит кнопку
«Читать выпуск» со ссылкой `?startapp=<slug>` и подсказывает, если бот не админ.

Тот же эффект вручную:

```bash
curl -s "https://api.telegram.org/bot$TOKEN/sendMessage" \
  -d chat_id=@channel_username \
  -d text="Выпуск № 02 · 23–28 ноября 2026" \
  --data-urlencode 'reply_markup={"inline_keyboard":[[{"text":"Читать выпуск","url":"https://t.me/labour_test_bot?startapp=2026-11-28"}]]}'
```

Важно: в канале кнопка должна быть обычной `url`-ссылкой. Тип `web_app` работает только
в личных чатах с ботом, в канале Telegram его отклонит.

## Глубокие ссылки

| Ссылка | Откроется |
|---|---|
| `?startapp` | последний выпуск |
| `?startapp=2026-11-28` | выпуск № 02 |
| `?startapp=2026-11-28~event11` | выпуск № 02, статья 11 |
| `?startapp=archive` | архив выпусков |

Неизвестный slug не даёт 404: роутер сверяется с `issues/index.json` и открывает последний выпуск.

## Новый выпуск

```bash
python tools/publish_issue.py "C:/путь/issue-03.html" --slug 2026-12-05 --number 03
```

Скрипт копирует страницу в `issues/2026-12-05.html`, подключает `assets/tg.*`, добавляет ссылку
«Архив» в навигацию, сам вытаскивает период, число событий и регионов, обновляет `issues/index.json`
(новые сверху). После этого достаточно закоммитить и запушить — обновится и архив, и точка входа.

Что делает Mini App сам: подставляет тёмную тему по `colorScheme`, показывает штатную кнопку «Назад»
на открытой статье, дедуплицирует share-ссылки, не отправляет никаких сетевых запросов кроме Telegram SDK.

Что пока не автоматизировано: авто-публикация анонсов по расписанию, поиск по всему архиву
(поиск работает внутри выпуска), статистика.
