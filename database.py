import sqlite3

DB_NAME = "weather.db"


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS cities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id INTEGER UNIQUE,
            name TEXT NOT NULL,
            country TEXT NOT NULL DEFAULT '',
            region TEXT DEFAULT '',
            latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
            longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
            population INTEGER DEFAULT 0 CHECK (population >= 0),
            note TEXT DEFAULT '',
            last_temperature REAL,
            saved_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            results INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    connection.commit()
    connection.close()


def add_city(city):
    connection = get_connection()
    cursor = connection.execute("""
        INSERT INTO cities (external_id, name, country, region, latitude, longitude, population, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (city.get("external_id"), city["name"], city.get("country", ""), city.get("region", ""),
          city["latitude"], city["longitude"], city.get("population", 0), city.get("note", "")))
    connection.commit()
    new_id = cursor.lastrowid
    connection.close()
    return new_id


def find_by_external(external_id):
    connection = get_connection()
    row = connection.execute("SELECT * FROM cities WHERE external_id = ?", (external_id,)).fetchone()
    connection.close()
    return row


def get_saved_external_ids():
    connection = get_connection()
    rows = connection.execute("SELECT external_id FROM cities WHERE external_id IS NOT NULL").fetchall()
    connection.close()
    return {row[0] for row in rows}


def get_cities(search="", country="", sort="saved"):
    order = {"name": "name", "population": "population DESC", "temperature": "last_temperature DESC",
             "saved": "saved_at DESC, id DESC"}.get(sort, "saved_at DESC, id DESC")
    sql = "SELECT * FROM cities WHERE (name LIKE ? OR region LIKE ? OR note LIKE ?)"
    params = [f"%{search}%"] * 3
    if country:
        sql += " AND country = ?"
        params.append(country)
    connection = get_connection()
    rows = connection.execute(sql + " ORDER BY " + order, params).fetchall()
    connection.close()
    return rows


def get_countries():
    connection = get_connection()
    rows = connection.execute("SELECT DISTINCT country FROM cities ORDER BY country").fetchall()
    connection.close()
    return [row[0] for row in rows]


def get_city(city_id):
    connection = get_connection()
    row = connection.execute("SELECT * FROM cities WHERE id = ?", (city_id,)).fetchone()
    connection.close()
    return row


def update_city(city_id, fields):
    allowed = [key for key in ("name", "note", "last_temperature") if key in fields]
    if not allowed:
        return
    connection = get_connection()
    connection.execute(
        "UPDATE cities SET " + ", ".join(f"{key} = ?" for key in allowed) + " WHERE id = ?",
        [fields[key] for key in allowed] + [city_id],
    )
    connection.commit()
    connection.close()


def delete_city(city_id):
    connection = get_connection()
    cursor = connection.execute("DELETE FROM cities WHERE id = ?", (city_id,))
    connection.commit()
    connection.close()
    return cursor.rowcount > 0


def add_search_query(query, results):
    connection = get_connection()
    last = connection.execute("SELECT query FROM search_history ORDER BY id DESC LIMIT 1").fetchone()
    if last and last[0] == query:
        connection.close()
        return
    connection.execute("INSERT INTO search_history (query, results) VALUES (?, ?)", (query, results))
    connection.commit()
    connection.close()


def get_history(limit=20):
    connection = get_connection()
    rows = connection.execute("SELECT * FROM search_history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    connection.close()
    return rows
