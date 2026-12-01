import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, url_for, abort, flash, Response

import database
from api import api
from api_service import search_cities, get_forecast, validate_city, ApiError

app = Flask(__name__)
app.secret_key = "open-meteo-weather"
app.json.ensure_ascii = False
app.register_blueprint(api)


def read_coordinates(args):
    try:
        lat, lon = float(args.get("lat", "")), float(args.get("lon", ""))
    except ValueError:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


@app.route("/")
def index():
    return render_template("index.html", history=database.get_history(6))


@app.route("/search")
def search():
    city = request.args.get("city", "").strip()
    message = validate_city(city)
    if message:
        return render_template("index.html", error=message, city=city, history=database.get_history(6))
    try:
        cities = search_cities(city)
    except ApiError as err:
        return render_template("results.html", city=city, cities=[], error=str(err))
    database.add_search_query(city, len(cities))
    return render_template("results.html", city=city, cities=cities, error=None,
                           saved_ids=database.get_saved_external_ids())


@app.route("/weather")
def weather():
    coords = read_coordinates(request.args)
    name = request.args.get("name", "Обране місце")
    if coords is None:
        return render_template("weather.html", name=name, error="Некоректні координати.", forecast=None), 400
    try:
        forecast = get_forecast(*coords)
    except ApiError as err:
        return render_template("weather.html", name=name, error=str(err), forecast=None)
    city_id = request.args.get("id", type=int)
    if city_id and database.get_city(city_id):
        database.update_city(city_id, {"last_temperature": forecast["temperature"]})
    return render_template("weather.html", name=name, forecast=forecast, error=None,
                           lat=coords[0], lon=coords[1])


@app.route("/chart.png")
def chart():
    coords = read_coordinates(request.args)
    if coords is None:
        abort(400)
    try:
        days = get_forecast(*coords)["days"]
    except ApiError:
        abort(503)
    dates = [d["date"][5:] for d in days]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(dates, [d["t_max"] for d in days], "o-", color="#d9534f", label="Максимум")
    ax.plot(dates, [d["t_min"] for d in days], "o-", color="#0d6efd", label="Мінімум")
    ax.fill_between(dates, [d["t_min"] for d in days], [d["t_max"] for d in days], color="#9ec5fe", alpha=.3)
    ax.bar(dates, [d["precipitation"] for d in days], color="#6c757d", alpha=.35, label="Опади, мм")
    ax.set_ylabel("°C / мм"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    plt.close(fig)
    return Response(buffer.getvalue(), mimetype="image/png")


@app.route("/save", methods=["POST"])
def save():
    form = request.form
    try:
        city = {
            "external_id": int(form["external_id"]),
            "name": form["name"].strip(), "country": form.get("country", ""), "region": form.get("region", ""),
            "latitude": float(form["latitude"]), "longitude": float(form["longitude"]),
            "population": int(form.get("population") or 0),
        }
    except (KeyError, ValueError):
        flash("Некоректні дані міста.", "danger")
        return redirect(url_for("index"))
    if database.find_by_external(city["external_id"]):
        flash(f"Місто «{city['name']}» вже є у збережених.", "warning")
    else:
        database.add_city(city)
        flash(f"Місто «{city['name']}» збережено.", "success")
    return redirect(form.get("back") or url_for("saved"))


@app.route("/saved")
def saved():
    q = request.args.get("q", "").strip()
    country = request.args.get("country", "")
    sort = request.args.get("sort", "saved")
    return render_template("saved.html", cities=database.get_cities(q, country, sort), q=q,
                           country=country, sort=sort, countries=database.get_countries())


@app.route("/saved/<int:city_id>/edit", methods=["GET", "POST"])
def edit(city_id):
    city = database.get_city(city_id)
    if city is None:
        abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        note = request.form.get("note", "").strip()
        if not name or len(name) > 60:
            return render_template("edit.html", city=dict(city) | {"name": name, "note": note},
                                   error="Назва не може бути порожньою або довшою за 60 символів.")
        database.update_city(city_id, {"name": name, "note": note})
        flash("Зміни збережено.", "success")
        return redirect(url_for("saved"))
    return render_template("edit.html", city=city, error=None)


@app.route("/saved/<int:city_id>/delete", methods=["POST"])
def delete(city_id):
    city = database.get_city(city_id)
    if city is None:
        abort(404)
    database.delete_city(city_id)
    flash(f"Місто «{city['name']}» видалено.", "success")
    return redirect(url_for("saved"))


@app.route("/history")
def history():
    return render_template("history.html", items=database.get_history(50))


@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return {"error": "Ресурс не знайдено."}, 404
    return render_template("404.html"), 404


database.init_db()

if __name__ == "__main__":
    app.run(debug=True)
