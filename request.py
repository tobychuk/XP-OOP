import os
import requests
from functools import lru_cache

BASE_URL = "https://api.gamebrain.co/v1"
@lru_cache(maxsize=128)
def find_best_game(query):
    resp = requests.get(
        f"{BASE_URL}/games",
        params={"query": query, "limit": 1},
        headers={"x-api-key": "4b093e2abdc7442fb30225e2824f1248"},
        timeout=5,
    )
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        return None

    hit = results[0]
    mean = (hit.get("rating") or {}).get("mean")
    return {
        "id": hit["id"],
        "title": hit["name"],
        "year": hit.get("year"),
        "rating": round(mean * 100) if mean is not None else None,
        "image": hit.get("image"),
    }

@lru_cache(maxsize=64)
def get_game_detail(game_id):
    resp = requests.get(
        f"{BASE_URL}/games/{game_id}",
        headers={"x-api-key": "4b093e2abdc7442fb30225e2824f1248"},
        timeout=5,
    )
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    d = resp.json()

    mean = (d.get("rating") or {}).get("mean")
    release = d.get("release_date") or ""
    playtime = d.get("playtime") or {}
    median = playtime.get("median")
    screenshots = d.get("screenshots") or []
    rating_obj = d.get("rating") or {}

    return {
        "id": d["id"],
        "title": d["name"],
        "year": int(release[:4]) if release[:4].isdigit() else None,
        "developer": d.get("developer"),
        "rating": round(mean * 100) if mean is not None else None,
        "image": d.get("image"),
        "description": d.get("short_description"),
        "genres": [g["name"] for g in d.get("genres", [])],
        "platforms": [p["name"] for p in d.get("platforms", [])],
        "screenshot": screenshots[0] if screenshots else None,
        "playtime_median": round(median) if median is not None else None,
        "rating_count": rating_obj.get("count"),

    }