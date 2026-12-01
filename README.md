# Weather Saver

Вебзастосунок на Flask для пошуку міст і перегляду прогнозу погоди через Open-Meteo. Обрані міста зберігаються в SQLite, їх можна шукати, фільтрувати, сортувати, редагувати та видаляти. Є власний REST API.

## Зовнішній API

Open-Meteo – https://open-meteo.com/

- Geocoding API: `https://geocoding-api.open-meteo.com/v1/search?name=...` – пошук міст;
- Forecast API: `https://api.open-meteo.com/v1/forecast?latitude=...&longitude=...` – поточна погода і прогноз на 7 днів.

Обмеження: ключ не потрібен; безкоштовно для некомерційного використання, до 10 000 запитів на день (5 000 на годину, 600 на хвилину). Дані поширюються за ліцензією CC BY 4.0, потрібне посилання на Open-Meteo.com.

## Запуск

```
pip install -r requirements.txt
python app.py
```

Адреса: http://127.0.0.1:5000. База `weather.db` створюється автоматично.

## Структура

```
app.py           – маршрути сторінок і графік прогнозу (matplotlib)
api.py           – власний REST API
api_service.py   – запити до Open-Meteo та перетворення відповіді
database.py      – робота з SQLite
templates/       – Jinja-шаблони (Bootstrap 5)
static/style.css – власні стилі
```

## База даних

**cities**

| Поле | Тип | Обмеження |
|---|---|---|
| id | INTEGER | PRIMARY KEY |
| external_id | INTEGER | UNIQUE – id міста в Open-Meteo, захист від дублів |
| name | TEXT | NOT NULL |
| country, region | TEXT | |
| latitude | REAL | NOT NULL, від −90 до 90 |
| longitude | REAL | NOT NULL, від −180 до 180 |
| population | INTEGER | ≥ 0 |
| note | TEXT | нотатка користувача |
| last_temperature | REAL | остання переглянута температура |
| saved_at | TEXT | дата збереження |

**search_history** – id, query, results, created_at.

## REST API

| Метод | URL | Опис | Коди |
|---|---|---|---|
| GET | /api/cities | список (параметри `q`, `country`, `sort`) | 200 |
| GET | /api/cities/<id> | одне місто | 200, 404 |
| POST | /api/cities | додати місто (`name`, `latitude`, `longitude` – обов'язкові) | 201, 400, 409 |
| PATCH | /api/cities/<id> | змінити `name`, `note` | 200, 400, 404 |
| DELETE | /api/cities/<id> | видалити | 200, 404 |
