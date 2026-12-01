# Lab10 — соціальна мережа Flask

## Запуск (Windows PowerShell)

Розпакуйте архів у нову папку, відкрийте її у VS Code. Не перезаписуйте стару базу даних.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app "app:create_app()" db upgrade
python -m flask --app "app:create_app()" run --debug --port 8080
```

Відкрийте http://127.0.0.1:8080/post/. Зареєструйте два акаунти через /users/register. Для адміністратора після реєстрації виконайте в окремому терміналі з активованим середовищем:

```powershell
python -m flask --app "app:create_app()" make-admin YOUR_USERNAME
```

Адмін-панель: /social/admin. Стрічка: /social/feed. Пошук людей: /social/people.

## База та Git

Архів містить чисту базу з міграціями, без особистих облікових записів з оригіналу. Для збереження старих даних зробіть резервну копію оригінального instance/lab6.sqlite, скопіюйте її замість нової та виконайте db upgrade. Старі незахешовані паролі не приймаються; встановіть новий командою `python -m flask --app "app:create_app()" reset-password USERNAME`. Архів не містить .git та .venv. Для здачі у власному репозиторії створіть `git switch -c Lab10` з Lab9, перенесіть файли (не перезаписуйте свою БД), зробіть коміт.

## Реалізація

User: role, bio, avatar. Post: image, comments, likes. Follow: складений первинний ключ (follower_id, followed_id). Like: складений ключ (post_id, user_id). Comment: зв'язки з User та Post. Міграція 10_social. Нові маршрути в app/social.py. Форми та POST/redirect/GET, без REST API. Форматування Markdown з кнопками, санітизація HTML через bleach. Зображення перевіряються Pillow та перекодовуються у JPEG. Нові операції зміни даних захищені Flask-WTF CSRF. Старі навчальні cookie/product маршрути залишено; це не повністю перевірений production-застосунок. Для публічного розгортання потрібні додатковий аудит, HTTPS, секретний ключ та обмеження запитів.

## Email

Скопіюйте .env.example у .env, встановіть власний SECRET_KEY та SMTP параметри. Сповіщення про підписку та коментар надсилаються через SMTP STARTTLS. Без налаштувань доставка пропускається. Реальну доставку не перевірено.

## Тести

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

22 тести пройшли в середовищі перевірки з бібліотеками з оригінального архіву та локальними Linux-залежностями. Через відсутність доступу до PyPI чисту інсталяцію requirements.txt не перевірено; для SQLAlchemy 2.1.8 у тестовому середовищі знадобилась адаптація чистого Python fallback (не включена до проєкту). Перевірено міграцію старої БД. Відеозвіт записує студент після запуску.
