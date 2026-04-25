# TurismKG (Django) — тепловая карта

## Запуск

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --clear
python manage.py runserver
```

Открой в браузере: `http://127.0.0.1:8000/`

## API

`GET /api/points/?date=YYYY-MM-DD&from=HH:MM&to=HH:MM`

Шаг времени — 30 минут (в UI `step=1800`).

