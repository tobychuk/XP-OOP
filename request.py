<<<<<<< HEAD
import random
import os
import requests
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()
BASE_API = os.getenv("BASE_API")

BASE_URL = "https://api.gamebrain.co/v1"
game_ids = ["297417", "468870", "1370228", "1615765"]
game_queries = ["MOLE", "devil may cry", "Resident Evil Requiem", "Hollow Knight: Silksong", "CONTROL Resonant", "007 First Light"]

@lru_cache(maxsize=128)
def find_best_game(query):
    resp = requests.get(
        f"{BASE_URL}/games",
        params={"query": query, "limit": 1},
        headers={"x-api-key": BASE_API},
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
        headers={"x-api-key": BASE_API},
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
        "description": d.get("description"),
        "genres": [g["name"] for g in d.get("genres", [])],
        "platforms": [p["name"] for p in d.get("platforms", [])],
        "screenshot": screenshots[0] if screenshots else None,
        "playtime_median": round(median) if median is not None else None,
        "rating_count": rating_obj.get("count"),
        "trailer": d.get("micro_trailer"),
        "offers": d.get("offers"),
        "stores": d.get("official_stores")


    }

import json
@lru_cache(maxsize=8)
def suggest_games(limit=6):
    genres =['adventure 2026', 'rpg 2026']
    resp = requests.get(
        f"{BASE_URL}/games",
        params={
            "query": f"{random.choice(genres)} games",
            "sort": "computed_rating",
            "sort-order": "desc",
            "limit": limit,
        },
        headers={"x-api-key": BASE_API},
        timeout=5,
    )
    resp.raise_for_status()

    games = []
    for g in resp.json().get("results", []):
        mean = (g.get("rating") or {}).get("mean")
        print(g['id'])
        # per game, inside the loop
        games.append({
            "id": g["id"],
            "title": g["name"],
            "year": g.get("year"),
            "image": g.get("image"),
            "rating": round(mean * 100) if mean is not None else None,
            "rating_count": (g.get("rating") or {}).get("count"),
        })
    return games

import random

@lru_cache(maxsize=8)
def suggest_news():
    game_id = random.choice(game_ids)

    resp = requests.get(
        f"{BASE_URL}/games/{game_id}/news",
        params={"limit": 6},
        headers={"x-api-key": BASE_API},
        timeout=5,
    )
    resp.raise_for_status()
    return [
        {
            "title": n["title"],
            "url": n.get("url"),
            "source": n.get("source"),
            "image": n.get("image"),
        }
        for n in resp.json().get("news", [])[:6]
    ]

@lru_cache(maxsize=8)
def suggest_game_of_the_day():
    game_query = random.choice(game_queries)
    resp = requests.get(
        f"{BASE_URL}/games/suggestions",
        params={"query": game_query, "limit": 1},
        headers={"x-api-key": BASE_API},
        timeout=5,
    )
    resp.raise_for_status()

    results = resp.json().get("results", [])
    if not results:
        return None

    n = results[0]
    mean = (n.get("rating") or {}).get("mean")
    return {
        "id": n.get("id"),
        "name": n["name"],
        "year": n.get("year"),
        "genre": n.get("genre"),
        "url": n.get("link"),
        "image": n.get("image"),
        "rating": round(mean * 100) if mean is not None else None,
    }
=======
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
>>>>>>> eefea5677b4f9aa72d897e45c3e702358209ca11
