from flask import Blueprint, jsonify, request

import database

api = Blueprint("api", __name__, url_prefix="/api")


def error(message, code):
    return jsonify({"error": message}), code


@api.after_request
def allow_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


def validate_coordinate(value, low, high, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return f"Поле '{field}' повинно бути числом."
    if not low <= value <= high:
        return f"Поле '{field}' повинно бути в межах від {low} до {high}."
    return None


@api.get("/cities")
def list_cities():
    rows = database.get_cities(request.args.get("q", ""), request.args.get("country", ""),
                               request.args.get("sort", "saved"))
    return jsonify([dict(r) for r in rows]), 200


@api.get("/cities/<int:city_id>")
def get_city(city_id):
    city = database.get_city(city_id)
    if city is None:
        return error(f"Місто з id={city_id} не знайдено.", 404)
    return jsonify(dict(city)), 200


@api.post("/cities")
def create_city():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Тіло запиту повинно бути JSON-об'єктом.", 400)
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        return error("Поле 'name' є обов'язковим непорожнім рядком.", 400)
    for field, low, high in (("latitude", -90, 90), ("longitude", -180, 180)):
        if field not in data:
            return error(f"Поле '{field}' є обов'язковим.", 400)
        message = validate_coordinate(data[field], low, high, field)
        if message:
            return error(message, 400)
    population = data.get("population", 0)
    if not isinstance(population, int) or isinstance(population, bool) or population < 0:
        return error("Поле 'population' повинно бути невід'ємним цілим числом.", 400)
    external_id = data.get("external_id")
    if external_id is not None:
        if not isinstance(external_id, int) or external_id <= 0:
            return error("Поле 'external_id' повинно бути додатним цілим числом.", 400)
        if database.find_by_external(external_id):
            return error(f"Місто з external_id={external_id} вже збережене.", 409)
    city = {
        "external_id": external_id, "name": name.strip(), "country": str(data.get("country", "")).strip(),
        "region": str(data.get("region", "")).strip(), "latitude": data["latitude"],
        "longitude": data["longitude"], "population": population, "note": str(data.get("note", "")).strip(),
    }
    new_id = database.add_city(city)
    return jsonify(dict(database.get_city(new_id))), 201


@api.patch("/cities/<int:city_id>")
def patch_city(city_id):
    if database.get_city(city_id) is None:
        return error(f"Місто з id={city_id} не знайдено.", 404)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return error("Передайте JSON-об'єкт з полями для зміни (name, note).", 400)
    unknown = [key for key in data if key not in ("name", "note")]
    if unknown:
        return error("Ці поля змінювати не можна: " + ", ".join(unknown) + ".", 400)
    if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
        return error("Поле 'name' не може бути порожнім.", 400)
    if "note" in data and not isinstance(data["note"], str):
        return error("Поле 'note' повинно бути рядком.", 400)
    database.update_city(city_id, {key: value.strip() for key, value in data.items()})
    return jsonify(dict(database.get_city(city_id))), 200


@api.delete("/cities/<int:city_id>")
def remove_city(city_id):
    if not database.delete_city(city_id):
        return error(f"Місто з id={city_id} не знайдено.", 404)
    return jsonify({"message": f"Місто з id={city_id} видалено."}), 200


@api.route("/cities", methods=["OPTIONS"])
@api.route("/cities/<int:city_id>", methods=["OPTIONS"])
def preflight(city_id=None):
    return "", 204
