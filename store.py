"""Gift catalog: Fake Store (20 items) plus DummyJSON (194 items). Public data, no secrets.

Ids are prefixed so the two stores never collide: fs-17 is Fake Store product 17,
dj-17 is DummyJSON product 17.
"""
import threading
from typing import Dict, List, Optional

import requests

FAKESTORE = "https://fakestoreapi.com"
DUMMYJSON = "https://dummyjson.com"

_catalog: Dict[str, dict] = {}
_lock = threading.Lock()


def _load():
    items = {}
    for p in requests.get(f"{FAKESTORE}/products", timeout=20).json():
        items[f"fs-{p['id']}"] = {
            "id": f"fs-{p['id']}", "title": p["title"], "price": float(p["price"]),
            "rating": float(p["rating"]["rate"]), "category": p["category"],
            "description": p["description"][:200],
        }
    data = requests.get(f"{DUMMYJSON}/products?limit=0", timeout=20).json()
    for p in data["products"]:
        items[f"dj-{p['id']}"] = {
            "id": f"dj-{p['id']}", "title": p["title"], "price": float(p["price"]),
            "rating": float(p.get("rating", 0)), "category": p["category"].replace("-", " "),
            "description": (p.get("description") or "")[:200],
        }
    return items


def catalog() -> Dict[str, dict]:
    with _lock:
        if not _catalog:
            _catalog.update(_load())
        return _catalog


def public(p: dict) -> dict:
    """The fields an elf or a phone is allowed to see."""
    return {k: p[k] for k in ("id", "title", "price", "rating", "category")}


def get(product_id: str) -> Optional[dict]:
    return catalog().get(product_id)


def categories() -> List[str]:
    return sorted({p["category"] for p in catalog().values()})


def search(keywords: str, max_price: float, exclude=(), limit: int = 5) -> List[dict]:
    words = [w for w in keywords.lower().replace(",", " ").split() if len(w) > 2]
    scored = []
    for p in catalog().values():
        if p["price"] > max_price or p["id"] in exclude:
            continue
        text = f"{p['title']} {p['description']} {p['category']}".lower()
        hits = sum(1 for w in words if w in text)
        if hits:
            scored.append((hits, p["rating"], p))
    scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
    return [public(p) for _, _, p in scored[:limit]]


def popular(max_price: float, exclude=(), limit: int = 5) -> List[dict]:
    ok = [p for p in catalog().values() if p["price"] <= max_price and p["id"] not in exclude]
    ok.sort(key=lambda p: p["rating"], reverse=True)
    return [public(p) for p in ok[:limit]]


def cheaper(product_id: str, max_price: float, exclude=()) -> Optional[dict]:
    """Deal hunter: a similar item (same category) that costs clearly less and is rated nearly as well."""
    base = get(product_id)
    if not base:
        return None
    options = [
        p for p in catalog().values()
        if p["category"] == base["category"] and p["id"] != product_id and p["id"] not in exclude
        and p["price"] <= min(max_price, base["price"] * 0.9)
        and p["rating"] >= base["rating"] - 0.7
    ]
    if not options:
        return None
    options.sort(key=lambda p: (p["rating"], -p["price"]), reverse=True)
    return public(options[0])
