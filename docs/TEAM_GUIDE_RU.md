# Как каждый заливает свою часть на GitHub

Проект готов: 71 тестов проходят, сайт задеплоен на https://learners-peer-tutoring.vercel.app. Проект разделён на **4 части, которые не пересекаются по файлам**. Каждый участник заливает свою часть **со своего аккаунта** в **один общий** репозиторий **https://github.com/Ansar0312/learners**: ветка → коммиты → Pull Request → ревью напарника → merge в `main`. Так в истории GitHub видно, кто что сделал.

## Части

| Архив | Кто (GitHub) | Что внутри | Ветка | Коммитов | Ревьюер PR |
|---|---|---|---|---|---|
| `part1_database.zip` | Student 1 — **dosvinci** | Docker PostgreSQL, модели (8 таблиц), миграции 0001–0007, сид-данные, настройка pytest, тесты входа и БД, ERD | `part1-database` | 11 | abayabay1234 |
| `part2_backend.zip` | Student 2 — **abayabay1234** | Argon2/JWT, схемы, сервисы (бронь, отзывы, чат, уведомления, рекомендации, профиль, избранное, очередь, смена пароля, админ), роутеры, `main.py`, тесты API | `part2-backend` | 17 | dosvinci |
| `part3_frontend_ui.zip` | Student 3 — **4-й участник** | `index.html`, CSS, картинка, `ui.js`, `views.js` (все экраны, форма профиля), чек-лист ручных тестов | `part3-frontend-ui` | 6 | Ansar0312 |
| `part4_integration.zip` | Student 4 — **Ansar0312** (залито: PR #1; обновления — отдельным PR) | `config.js`, `api.js`, `app.js` (fetch, токен, опрос сервера), Vercel, README, план защиты, этот гайд | `part4-integration` | 7 | 4-й участник |

В каждом архиве лежат папка `files/` (файлы уже разложены по путям проекта) и `ИНСТРУКЦИЯ.md` с готовыми командами.

## Порядок

1. Репозиторий уже создан владельцем `Ansar0312` (с README, ветка `main` есть). `dosvinci` и `abayabay1234` приглашены как collaborators — **примите приглашение** (письмо от GitHub или https://github.com/Ansar0312/learners/invitations). Четвёртого участника владелец добавляет: **Settings → Collaborators → Add people**.
2. Каждый получает свой zip и выполняет шаги из `ИНСТРУКЦИЯ.md`:
   - `git config` — указать свой аккаунт;
   - `git clone` и `git checkout -b part…`;
   - скопировать `files/` в репозиторий;
   - сделать коммиты одним блоком команд;
   - `git push` и создать Pull Request.
3. **Порядок не важен** — можно всем одновременно. Части не трогают одни и те же файлы, поэтому конфликтов не будет. Файл `README.md`, созданный GitHub, просто заменится на настоящий из части 4.
4. Ревьюер открывает PR → **Files changed**, оставляет хотя бы один комментарий и нажимает **Review changes → Approve**. Автор нажимает **Merge pull request**.

> Проект целиком заработает, когда в `main` будут смержены все 4 части. До этого запускать его из `main` не нужно.

Пример (Student 1, macOS/Linux или Git Bash на Windows):

```bash
git clone https://github.com/Ansar0312/learners.git learners-repo
```

```bash
cd learners-repo && git checkout -b part1-database && cp -R ~/Downloads/part1_database/files/. .
```

Затем блок `git add … && git commit …` из инструкции и:

```bash
git push -u origin part1-database
```

## Частые проблемы

| Проблема | Что делать |
|---|---|
| Коммиты не отображаются в профиле GitHub | `git config --global user.email` должен совпадать с почтой аккаунта GitHub (Settings → Emails) |
| `Permission denied` / `403` при push | не принято приглашение в репозиторий: https://github.com/Ansar0312/learners/invitations |
| `git push` просит пароль | войти через `gh auth login` или создать на GitHub **Personal access token (classic)** с галочкой `repo` и ввести его вместо пароля. Токен никому не пересылать |
| `src refspec … does not match any` | коммиты не сделались. Проверьте `git status` и повторите блок `git add …` |
| `cp: … No such file or directory` | неверный путь к папке части: распакуйте zip в «Загрузки» или исправьте путь |
| Случайно закоммитили `.env` | сообщите команде, выполните `git rm --cached backend/.env`, закоммитьте и **смените** `JWT_SECRET` и пароль БД |

## После всех merge (вместе)

1. Свежий клон на чужом ноутбуке, установка строго по README — проект должен запуститься.
2. `pytest` — 71 passed.
3. Пройти [MANUAL_TESTS.md](MANUAL_TESTS.md).
4. Тег и архив для Moodle:

```bash
git tag -a v1.0 -m "Final submission" && git push origin v1.0
```

```bash
git archive --format=zip -o learners-v1.0.zip v1.0
```

В Moodle сдаётся: ссылка на GitHub-репозиторий, этот zip, слайды (PPTX/PDF) и ссылка на сайт.

## Защита

Каждый объясняет свою часть **и** весь путь запроса: клик → fetch → роутер → сервис → БД → ответ → DOM. Вопросы по ролям и сценарий демо — в [DEFENCE.md](DEFENCE.md). Перед защитой прочитайте построчно все файлы своей части: их список есть в конце вашей `ИНСТРУКЦИЯ.md`.
