from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import requests

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pathlib import Path
import requests

app = FastAPI()

# Абсолютный путь к папке с main.py — шаблоны будут найдены всегда
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR))

FEEDS = {"significant", "4.5", "2.5", "1.0", "all"}
PERIODS = {"hour", "day", "week", "month"}

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "earthquakes": [], "error": None,
            "min_mag": "4.5", "period": "day", "country": ""
        }
    )

@app.get("/earthquakes")
def get_earthquakes(
    request: Request,
    min_mag: str = "4.5",
    period: str = "day",
    country: str = ""
):
    feed_key = min_mag if min_mag in FEEDS else "4.5"
    if period not in PERIODS:
        period = "day"

    url = f"https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/{feed_key}_{period}.geojson"

    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        country_lower = country.strip().lower()
        earthquakes = []

        for feature in data.get("features", []):
            props = feature.get("properties", {})
            coords = feature.get("geometry", {}).get("coordinates", [0, 0, 0])
            lon, lat, depth = coords[0], coords[1], coords[2] if len(coords) > 2 else None
            place = props.get("place") or ""

            # Фильтр по стране (подстрока в place)
            if country_lower and country_lower not in place.lower():
                continue

            earthquakes.append({
                "mag": props.get("mag"),
                "place": place,
                "time": props.get("time"),
                "depth": depth,
                "lat": lat,
                "lon": lon,
                "url": props.get("url"),
            })

        earthquakes.sort(key=lambda x: x["time"] or 0, reverse=True)

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "earthquakes": earthquakes,
                "error": None,
                "min_mag": min_mag,
                "period": period,
                "country": country,
            }
        )
    except Exception as e:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "earthquakes": [], "error": str(e),
                "min_mag": min_mag, "period": period, "country": country,
            }
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)