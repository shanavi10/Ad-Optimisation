from __future__ import annotations

import hashlib
import hmac
import json
import os
import random
import re
import secrets
import sqlite3
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote_plus, urlparse


DATABASE = "tradetalk_preview.sqlite3"
SESSIONS: dict[str, dict] = {}

CATEGORIES = [
    "Electronics",
    "Fashion",
    "Accessories",
    "Sports",
    "Groceries",
    "Beauty & Personal Care",
    "Home & Kitchen",
]

CATEGORY_TERMS = {
    "Electronics": ["wireless headphones", "smart phone", "laptop", "smart watch", "bluetooth speaker"],
    "Fashion": ["running shoes", "denim jacket", "summer dress", "cotton shirt", "sneakers"],
    "Accessories": ["leather wallet", "travel backpack", "sunglasses", "handbag", "watch"],
    "Sports": ["yoga mat", "football", "training shoes", "tennis racket", "fitness band"],
    "Groceries": ["organic coffee", "breakfast cereal", "olive oil", "fresh fruits", "snack basket"],
    "Beauty & Personal Care": ["skin care kit", "hair dryer", "face serum", "makeup brush", "body lotion"],
    "Home & Kitchen": ["air fryer", "cookware set", "coffee maker", "storage organizer", "table lamp"],
}

CATEGORY_IMAGE_QUERIES = {
    "Electronics": "consumer electronics product",
    "Fashion": "fashion clothing product",
    "Accessories": "fashion accessories product",
    "Sports": "sports equipment product",
    "Groceries": "grocery food product",
    "Beauty & Personal Care": "beauty skincare product",
    "Home & Kitchen": "kitchen appliance product",
}

PRODUCT_IMAGE_ALIASES = [
    ("laptop", "laptop"),
    ("headphone", "headphones"),
    ("phone", "smartphone"),
    ("speaker", "speaker"),
    ("watch", "watch"),
    ("shoe", "shoes"),
    ("sneaker", "shoes"),
    ("dress", "fashion"),
    ("shirt", "fashion"),
    ("jacket", "fashion"),
    ("wallet", "accessories"),
    ("backpack", "accessories"),
    ("sunglasses", "accessories"),
    ("handbag", "accessories"),
    ("yoga", "sports"),
    ("football", "sports"),
    ("racket", "sports"),
    ("coffee", "groceries"),
    ("cereal", "groceries"),
    ("olive oil", "groceries"),
    ("fruit", "groceries"),
    ("snack", "groceries"),
    ("face cream", "beauty"),
    ("cream", "beauty"),
    ("serum", "beauty"),
    ("makeup", "beauty"),
    ("lotion", "beauty"),
    ("hair dryer", "beauty"),
    ("blender", "kitchen"),
    ("air fryer", "kitchen"),
    ("cookware", "kitchen"),
    ("coffee maker", "kitchen"),
    ("lamp", "home"),
]

IMAGE_POOLS = {
    "laptop": ["1517336714731-489689fd1ca8", "1496181133206-80ce9b88a853", "1516321318423-f06f85e504b3", "1522199755839-a2bacb67c546"],
    "smartphone": ["1511707171634-5f897ff02aa9", "1598327105666-5b89351aff97", "1523206489230-c012c64b2b48", "1546054454-aa26e2b734c7"],
    "headphones": ["1505740420928-5e560c06d30e", "1484704849700-f032a568e944", "1545127398-14699f92334b"],
    "speaker": ["1608043152269-423dbba4e7e1", "1545454675-3531b543be5d", "1589003077984-894e133dabab", "1558089687-f282ffcbc126"],
    "watch": ["1523275335684-37898b6baf30", "1434493789847-2f02dc6ca35d", "1508685096489-7aacd43bd3b1", "1524805444758-089113d48a6d"],
    "fashion": ["1523381210434-271e8be1f52b", "1489987707025-afc232f7ea0f", "1529139574466-a303027c1d8b", "1520975954732-35dd22299614", "1515886657613-9f3515b0c78f", "1483985988355-763728e1935b", "1496747611176-843222e1e57c", "1503342217505-b0a15ec3261c", "1521572163474-6864f9cf17ab", "1490481651871-ab68de25d43d", "1525507119028-ed4c629a60a3", "1512436991641-6745cdb1723f"],
    "shoes": ["1542291026-7eec264c27ff", "1549298916-b41d501d3772", "1460353581641-37baddab0fa2", "1543163521-1bf539c55dd2", "1515955656352-a1fa3ffcd111", "1600185365483-26d7a4cc7519", "1560769629-975ec94e6a86", "1525966222134-fcfa99b8ae77", "1575537302964-96cd47c06b1b", "1491553895911-0055eca6402d", "1608231387042-66d1773070a5", "1603808033192-082d6919d3e1"],
    "accessories": ["1553062407-98eeb64c6a62", "1556306535-38febf6782e7", "1523170335258-f5ed11844a49", "1523779105320-d1cd346ff52b", "1584917865442-de89df76afd3", "1522312346375-d1a52e2b99b3", "1506629905607-d405b7a30db9", "1511499767150-a48a237f0083", "1556740738-b6a63e27c4df", "1572635196237-14b3f281503f", "1548036328-c9fa89d128fa", "1511556532299-8f662fc26c06"],
    "sports": ["1518611012118-696072aa579a", "1571019613454-1cb2f99b2d8b", "1517649763962-0c623066013b", "1521412644187-c49fa049e84d", "1579952363873-27f3bade9f55", "1486218119243-13883505764c", "1461896836934-ffe607ba8211", "1547347298-4074fc3086f0", "1517836357463-d25dfeac3438", "1576678927484-cc907957088c", "1587280501635-68a0e82cd5ff", "1599058917212-d750089bc07e"],
    "groceries": ["1542838132-92c53300491e", "1518843875459-f738682238a6", "1506617564039-2f3b650b7010", "1488459716781-31db52582fe9", "1606787366850-de6330128bfc", "1543362906-acfc16c67564", "1498837167922-ddd27525d352", "1482049016688-2d3e1b311543", "1476224203421-9ac39bcb3327", "1505576399279-565b52d4ac71", "1528825871115-3581a5387919", "1567306226416-28f0efdc88ce"],
    "beauty": ["1522335789203-aabd1fc54bc9", "1596462502278-27bfdc403348", "1571781926291-c477ebfd024b", "1608248543803-ba4f8c70ae0b", "1620916566398-39f1143ab7be", "1570194065650-d99fb4bedf0a", "1598440947619-2c35fc9aa908", "1512496015851-a90fb38ba796", "1596755389378-c31d21fd1273", "1600428877878-1a0fd85beda7", "1617897903246-719242758050", "1612817288484-6f916006741a"],
    "kitchen": ["1556911220-bff31c812dba", "1556909114-f6e7ad7d3136", "1586201375761-83865001e31c", "1570222094114-d054a817e56b", "1585515320310-259814833e62", "1556910103-1c02745aae4d", "1556912172-45b7abe8b7e1", "1556909172-54557c7e4fb7", "1556911261-6bd341186b2f", "1590794056226-79ef3a8147e1", "1565538810643-b5bdb714032a", "1610701596007-11502861dcfa"],
    "home": ["1513506003901-1e6a229e2d15", "1555041469-a586c61ea9bc", "1505693416388-ac5ce068fe85", "1616486338812-3dadae4b4ace", "1540932239986-30128078f3c5", "1484154218962-a197022b5858", "1505693416388-ac5ce068fe85", "1618220179428-22790b461013", "1598928506311-c55ded91a20c", "1560448204-e02f11c3d0e2", "1567016432779-094069958ea5", "1618221118493-9cfa1a1c00da"],
    "Electronics": ["1517336714731-489689fd1ca8", "1511707171634-5f897ff02aa9", "1505740420928-5e560c06d30e", "1523275335684-37898b6baf30", "1608043152269-423dbba4e7e1"],
    "Fashion": ["1542291026-7eec264c27ff", "1523381210434-271e8be1f52b", "1489987707025-afc232f7ea0f", "1529139574466-a303027c1d8b", "1515886657613-9f3515b0c78f"],
    "Accessories": ["1553062407-98eeb64c6a62", "1556306535-38febf6782e7", "1523170335258-f5ed11844a49", "1523779105320-d1cd346ff52b", "1584917865442-de89df76afd3"],
    "Sports": ["1518611012118-696072aa579a", "1571019613454-1cb2f99b2d8b", "1517649763962-0c623066013b", "1521412644187-c49fa049e84d", "1579952363873-27f3bade9f55"],
    "Groceries": ["1542838132-92c53300491e", "1518843875459-f738682238a6", "1506617564039-2f3b650b7010", "1488459716781-31db52582fe9", "1606787366850-de6330128bfc"],
    "Beauty & Personal Care": ["1522335789203-aabd1fc54bc9", "1596462502278-27bfdc403348", "1571781926291-c477ebfd024b", "1608248543803-ba4f8c70ae0b", "1620916566398-39f1143ab7be"],
    "Home & Kitchen": ["1556911220-bff31c812dba", "1556909114-f6e7ad7d3136", "1586201375761-83865001e31c", "1570222094114-d054a817e56b", "1585515320310-259814833e62"],
}

CATEGORY_IMAGE_KEYS = {
    "Electronics": ["headphones", "smartphone", "laptop", "watch", "speaker", "Electronics"],
    "Fashion": ["shoes", "fashion", "Fashion"],
    "Accessories": ["accessories", "Accessories"],
    "Sports": ["sports", "Sports"],
    "Groceries": ["groceries", "Groceries"],
    "Beauty & Personal Care": ["beauty", "Beauty & Personal Care"],
    "Home & Kitchen": ["kitchen", "home", "Home & Kitchen"],
}

POSITIVE = {"accept", "agree", "amazing", "buy", "deal", "fair", "good", "great", "happy", "like", "love", "yes"}
NEGATIVE = {"bad", "costly", "dislike", "expensive", "hate", "high", "no", "reject", "terrible", "worst"}
EXIT_PHRASES = ["i don't like this product", "i do not like this product", "no deal", "not interested"]


def now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def conn() -> sqlite3.Connection:
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def init_db() -> None:
    with conn() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                started_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS negotiations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                image_url TEXT NOT NULL,
                list_price REAL NOT NULL,
                min_price REAL NOT NULL,
                current_offer REAL NOT NULL,
                final_price REAL,
                status TEXT NOT NULL,
                discount REAL DEFAULT 0,
                sentiment_score REAL DEFAULT 0,
                sentiment_label TEXT DEFAULT 'Neutral',
                transcript TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                ended_at TEXT
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                negotiation_id INTEGER NOT NULL,
                sender TEXT NOT NULL,
                message TEXT NOT NULL,
                sentiment_score REAL DEFAULT 0,
                sentiment_label TEXT DEFAULT 'Neutral',
                created_at TEXT NOT NULL
            );
            """
        )


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}:{digest}"


def verify_password(stored: str, password: str) -> bool:
    salt, digest = stored.split(":", 1)
    test = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return hmac.compare_digest(digest, test)


def money(value: float) -> str:
    return f"${value:,.2f}"


def det(seed: str, low: int, high: int) -> int:
    value = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16)
    return low + value % (high - low + 1)


def infer_category(query: str) -> str:
    q = query.lower()
    rules = {
        "Electronics": ["phone", "laptop", "headphone", "watch", "speaker", "camera"],
        "Fashion": ["shoe", "dress", "shirt", "jeans", "jacket", "sneaker"],
        "Accessories": ["wallet", "bag", "sunglasses", "belt", "backpack"],
        "Sports": ["ball", "racket", "gym", "fitness", "yoga", "sports"],
        "Groceries": ["rice", "coffee", "fruit", "snack", "grocery", "oil", "cereal"],
        "Beauty & Personal Care": ["beauty", "skin", "serum", "makeup", "lotion", "hair"],
        "Home & Kitchen": ["kitchen", "lamp", "cookware", "air fryer", "mixer", "home"],
    }
    for category, words in rules.items():
        if any(word in q for word in words):
            return category
    return random.choice(CATEGORIES)


def image_key(product_name: str, category: str, base_term: str) -> str:
    haystack = f"{product_name} {base_term}".lower()
    for keyword, key in PRODUCT_IMAGE_ALIASES:
        if keyword in haystack:
            return key
    return category if category in IMAGE_POOLS else "home"


def image_url(keys: str | list[str], signature: int, used: set[str] | None = None, avoid: set[str] | None = None) -> str:
    if isinstance(keys, str):
        keys = [keys]
    groups = []
    for key in keys:
        group = list(dict.fromkeys(IMAGE_POOLS.get(key, [])))
        if group:
            groups.append(group)
    if not groups:
        groups.append(IMAGE_POOLS["home"])

    used = used if used is not None else set()
    avoid = avoid if avoid is not None else set()
    photo_id = groups[-1][signature % len(groups[-1])]
    for group in groups:
        for offset in range(len(group)):
            candidate = group[(signature + offset) % len(group)]
            if candidate not in used and candidate not in avoid:
                photo_id = candidate
                used.add(photo_id)
                return f"https://images.unsplash.com/photo-{photo_id}?auto=format&fit=crop&w=640&h=480&q=80"
    used.add(photo_id)
    return f"https://images.unsplash.com/photo-{photo_id}?auto=format&fit=crop&w=640&h=480&q=80"


def generate_products(query: str = "", category: str = "") -> list[dict]:
    adjectives = ["Premium", "Smart", "Urban", "Classic", "Pro", "Signature", "Everyday", "Elite", "Compact", "Deluxe"]
    suffixes = ["Set", "Pack", "Edition", "Bundle", "Series", "Kit", "Plus", "Max"]
    selected = category if category in CATEGORIES else ""
    terms = CATEGORY_TERMS.get(selected) or [query.strip() or "popular product"]
    products = []
    used_primary_images: set[str] = set()
    used_fallback_images: set[str] = set()
    used_final_images: set[str] = set()
    for i in range(12):
        base = terms[i % len(terms)]
        cat = selected or infer_category(base)
        name = f"{adjectives[(i + det(base, 0, 99)) % len(adjectives)]} {(query.strip() or base).title()} {suffixes[(i * 2 + det(base, 0, 99)) % len(suffixes)]}"
        low, high = {
            "Electronics": (49, 1599),
            "Fashion": (19, 299),
            "Accessories": (14, 249),
            "Sports": (15, 599),
            "Groceries": (5, 99),
            "Beauty & Personal Care": (8, 199),
            "Home & Kitchen": (20, 899),
        }.get(cat, (15, 499))
        price = det(f"{name}:{cat}", low * 100, high * 100) / 100
        lock = det(f"{name}:{i}", 1000, 999999)
        primary_key = image_key(name, cat, base)
        image_keys = [primary_key] + [key for key in CATEGORY_IMAGE_KEYS.get(cat, [cat]) if key != primary_key]
        products.append(
            {
                "id": hashlib.md5(f"{name}:{price}".encode()).hexdigest()[:12],
                "name": name,
                "price": round(price, 2),
                "price_display": money(price),
                "category": cat,
                "image_url": image_url(image_keys, lock + i, used_primary_images),
                "fallback_image_url": image_url(list(reversed(image_keys)), lock + i + 17, used_fallback_images, used_primary_images),
                "category_image_url": image_url(CATEGORY_IMAGE_KEYS.get(cat, [cat]), lock + i + 37, used_final_images, used_primary_images | used_fallback_images),
            }
        )
    return products


def sentiment(text: str) -> tuple[str, float]:
    words = re.findall(r"[a-z']+", text.lower())
    score = sum(1 for w in words if w in POSITIVE) - sum(1 for w in words if w in NEGATIVE)
    normalized = max(-1.0, min(1.0, score / max(3, len(words) / 2 or 3)))
    if normalized > 0.15:
        return "Positive", normalized
    if normalized < -0.15:
        return "Negative", normalized
    return "Neutral", normalized


def negotiate(row: sqlite3.Row, message: str, label: str) -> dict:
    text = message.lower().strip()
    list_price = float(row["list_price"])
    min_price = float(row["min_price"])
    offer = float(row["current_offer"])
    if any(phrase in text for phrase in EXIT_PHRASES):
        return {"status": "rejected", "offer": offer, "reply": "No problem. I have ended this negotiation for you."}
    if re.search(r"\b(accept|accepted|deal|yes|buy|confirm|okay|ok)\b", text):
        return {"status": "accepted", "offer": offer, "reply": f"Excellent. I can confirm the deal at {money(offer)}."}
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]
    requested = nums[0] if nums else None
    step = list_price * (0.038 if label == "Positive" else 0.055 if label == "Negative" else 0.045)
    if requested and requested >= min_price:
        offer = max(requested, min_price)
        return {"status": "active", "offer": offer, "reply": f"I can meet you at {money(offer)}. Say accept to finalize."}
    offer = max(min_price, offer - step)
    reply = f"My best improved offer is {money(offer)}."
    if requested and requested < min_price:
        reply = f"That is below my minimum, but I can still offer {money(offer)}."
    if offer <= min_price + 0.01:
        reply = f"{money(min_price)} is my absolute best price. I cannot go lower."
    return {"status": "active", "offer": round(offer, 2), "reply": reply}


CSS = """
<style>
*{box-sizing:border-box}body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:#f6f8fc;color:#172033}a{text-decoration:none;color:inherit}.btn{border:0;border-radius:8px;padding:11px 16px;background:#2563eb;color:white;font-weight:800;cursor:pointer;display:inline-flex;justify-content:center}.btn.secondary{background:#eef2ff;color:#334155}.btn.green{background:#0f9f6e}.topbar{height:68px;display:flex;align-items:center;justify-content:space-between;padding:0 34px;background:white;border-bottom:1px solid #e6e9f2;position:sticky;top:0;z-index:5}.brand{font-weight:900;font-size:20px}.page{max-width:1180px;margin:auto;padding:34px 22px 56px}.role-shell,.auth-bg{min-height:100vh;display:grid;place-items:center;padding:28px;background:linear-gradient(120deg,rgba(7,18,38,.72),rgba(30,41,59,.34)),url('https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?auto=format&fit=crop&w=1800&q=80') center/cover fixed}.auth-bg{background:linear-gradient(115deg,rgba(11,18,32,.76),rgba(38,45,72,.42)),url('https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=1800&q=80') center/cover fixed}.role-panel{width:min(760px,100%);color:white;text-align:center}.role-panel h1{font-size:clamp(36px,7vw,66px);margin:0 0 12px}.role-panel p{color:rgba(255,255,255,.84);line-height:1.6}.role-actions{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.role-card,.auth-card,.product-card,.side,.chat,.kpi,.chart,.status-card{background:white;border:1px solid #e6e9f2;border-radius:8px;box-shadow:0 18px 45px rgba(23,32,51,.12)}.role-card{color:#172033;text-align:left;padding:26px}.role-card strong{display:block;font-size:22px;margin-bottom:8px}.role-card span,.muted{color:#687083}.auth-card{width:min(430px,100%);padding:30px}.auth-card h1{margin:0 0 8px}.field{margin-bottom:15px}.field label{display:block;font-weight:800;margin-bottom:7px}.field input,.search input,.chat-form input{width:100%;padding:13px 14px;border:1px solid #cfd5e3;border-radius:8px}.error{background:#fef2f2;color:#b91c1c;border:1px solid #fecaca;padding:10px;border-radius:8px;margin-bottom:14px}.hint{color:#687083;font-size:14px;margin-top:14px}.home-title{text-align:center;font-size:clamp(28px,4vw,46px);white-space:nowrap}.search{display:flex;gap:10px;width:min(760px,100%);margin:0 auto 28px}.categories{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-bottom:28px}.category{border:1px solid #e6e9f2;background:white;border-radius:8px;padding:14px;font-weight:800;cursor:pointer}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px}.product-card{overflow:hidden;display:flex;flex-direction:column;min-height:390px}.product-card img{width:100%;aspect-ratio:4/3;object-fit:cover;background:#edf2f7}.product-body{padding:15px;display:flex;flex:1;flex-direction:column;gap:9px}.product-name{font-weight:900;line-height:1.35}.price{font-size:22px;font-weight:950;margin-top:auto}.chat-layout{display:grid;grid-template-columns:310px 1fr;gap:18px}.side{overflow:hidden}.side img{width:100%;aspect-ratio:4/3;object-fit:cover}.side div{padding:16px}.chat{min-height:620px;display:flex;flex-direction:column;overflow:hidden}.chat-head{padding:17px 20px;border-bottom:1px solid #e6e9f2;display:flex;justify-content:space-between}.stream{flex:1;padding:20px;overflow:auto;display:flex;flex-direction:column;gap:12px}.bubble{max-width:72%;padding:12px 14px;border-radius:8px;line-height:1.48}.ai{background:#eef2ff;align-self:flex-start}.user{background:#172033;color:white;align-self:flex-end}.chat-form{display:flex;gap:10px;border-top:1px solid #e6e9f2;padding:14px}.status-page{min-height:100vh;display:grid;place-items:center;padding:24px}.status-card{padding:34px;max-width:560px;text-align:center}.dash{background:linear-gradient(135deg,#f8fbff,#f4f0ff);min-height:100vh}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:18px}.kpi{padding:18px}.kpi span{color:#687083}.kpi strong{display:block;font-size:30px;margin-top:8px}.charts{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.chart{padding:18px}table{width:100%;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid #e6e9f2;padding:11px 8px;font-size:14px}@media(max-width:780px){.role-actions,.chat-layout,.charts{grid-template-columns:1fr}.home-title{white-space:normal}.search{flex-direction:column}.bubble{max-width:90%}}
</style>
"""


def page(title: str, body: str, chart: bool = False) -> bytes:
    chart_js = '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>' if chart else ""
    return f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{title}</title>{CSS}{chart_js}</head><body>{body}</body></html>".encode()


def esc(text) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Handler(BaseHTTPRequestHandler):
    def session(self) -> dict:
        raw = self.headers.get("Cookie", "")
        jar = cookies.SimpleCookie(raw)
        sid = jar.get("sid")
        if sid and sid.value in SESSIONS:
            return SESSIONS[sid.value]
        return {}

    def send(self, content: bytes, status=200, content_type="text/html", sid: str | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        if sid:
            self.send_header("Set-Cookie", f"sid={sid}; Path=/; HttpOnly; SameSite=Lax")
        self.end_headers()
        self.wfile.write(content)

    def redirect(self, path: str, sid: str | None = None):
        self.send_response(302)
        self.send_header("Location", path)
        if sid:
            self.send_header("Set-Cookie", f"sid={sid}; Path=/; HttpOnly; SameSite=Lax")
        self.end_headers()

    def require(self, role: str) -> dict | None:
        s = self.session()
        if s.get("role") != role:
            self.redirect("/admin/dashboard" if s.get("role") == "admin" else "/home" if s.get("role") == "user" else "/")
            return None
        return s

    def form(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        return {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode()).items()}

    def json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        return json.loads(self.rfile.read(length).decode() or "{}")

    def log_activity(self, user_id, action, detail=""):
        with conn() as db:
            db.execute("INSERT INTO activities(user_id,action,detail,created_at) VALUES(?,?,?,?)", (user_id, action, detail, now()))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        s = self.session()
        if path == "/":
            if s.get("role") == "user":
                return self.redirect("/home")
            if s.get("role") == "admin":
                return self.redirect("/admin/dashboard")
            return self.send(page("TradeTalk AI", """<main class="role-shell"><section class="role-panel"><h1>TradeTalk AI</h1><p>Smart e-commerce negotiation with realistic product search and analytics.</p><div class="role-actions"><a class="role-card" href="/login/user"><strong>Login as User</strong><span>Browse, search, and negotiate with the AI seller.</span></a><a class="role-card" href="/login/admin"><strong>Login as Admin</strong><span>Open the separated dashboard and analytics.</span></a></div></section></main>"""))
        if path in ("/login/user", "/login/admin"):
            return self.auth(path.rsplit("/", 1)[-1])
        if path == "/register":
            return self.register()
        if path == "/register/admin":
            return self.register_admin()
        if path == "/setup-admin":
            return self.setup_admin()
        if path == "/logout":
            sid = cookies.SimpleCookie(self.headers.get("Cookie", "")).get("sid")
            if sid:
                SESSIONS.pop(sid.value, None)
            return self.redirect("/", "deleted; Max-Age=0")
        if path == "/preview-login":
            return self.preview_login()
        if path == "/home":
            return self.home()
        if path == "/api/products":
            return self.api_products(parsed)
        if path.startswith("/negotiate/"):
            return self.negotiation_page(int(path.split("/")[-1]))
        if path.startswith("/deal-accepted/"):
            return self.outcome(int(path.split("/")[-1]), True)
        if path.startswith("/deal-rejected/"):
            return self.outcome(int(path.split("/")[-1]), False)
        if path == "/admin/dashboard":
            return self.dashboard()
        return self.redirect("/")

    def do_POST(self):
        path = urlparse(self.path).path
        if path in ("/login/user", "/login/admin"):
            return self.login(path.rsplit("/", 1)[-1])
        if path == "/register":
            return self.create_user()
        if path == "/register/admin":
            return self.create_admin_account()
        if path == "/setup-admin":
            return self.create_admin()
        if path == "/api/start-negotiation":
            return self.start_negotiation()
        if path.startswith("/api/negotiate/"):
            return self.api_negotiate(int(path.split("/")[-1]))
        return self.redirect("/")

    def auth(self, role: str, error: str = ""):
        setup = ""
        reg = ""
        with conn() as db:
            admin_exists = db.execute("SELECT COUNT(*) c FROM users WHERE role='admin'").fetchone()["c"]
        if role == "admin":
            setup = '<div class="hint">Need admin access? <a href="/register/admin"><strong>Create admin account</strong></a></div>'
            if not admin_exists:
                setup += '<div class="hint">No admin account exists yet. You can create one above.</div>'
        if role == "user":
            reg = '<div class="hint">New here? <a href="/register"><strong>Create a user account</strong></a></div>'
        title = "Admin Login" if role == "admin" else "User Login"
        body = f"""<main class="auth-bg"><form class="auth-card" method="post"><h1>{title}</h1><p class="muted">Enter your credentials to continue.</p>{'<div class="error">'+error+'</div>' if error else ''}<div class="field"><label>Username</label><input name="username" required></div><div class="field"><label>Password</label><input name="password" type="password" required></div><button class="btn" style="width:100%">Login</button>{reg}{setup}<div class="hint"><a href="/">Back to role selection</a></div></form></main>"""
        return self.send(page(title, body))

    def login(self, role: str):
        data = self.form()
        with conn() as db:
            user = db.execute("SELECT * FROM users WHERE username=? AND role=?", (data.get("username", ""), role)).fetchone()
        if not user or not verify_password(user["password_hash"], data.get("password", "")):
            return self.auth(role, "Invalid username or password.")
        sid = secrets.token_urlsafe(32)
        SESSIONS[sid] = {"user_id": user["id"], "username": user["username"], "role": role}
        with conn() as db:
            db.execute("INSERT INTO user_sessions(user_id,role,started_at) VALUES(?,?,?)", (user["id"], role, now()))
        self.log_activity(user["id"], "login", role)
        return self.redirect("/admin/dashboard" if role == "admin" else "/home", sid)

    def preview_login(self):
        with conn() as db:
            user = db.execute("SELECT * FROM users WHERE username=? AND role='user'", ("preview_user",)).fetchone()
            if not user:
                db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)", ("preview_user", hash_password("preview123"), "user", now()))
                user = db.execute("SELECT * FROM users WHERE username=? AND role='user'", ("preview_user",)).fetchone()
            sid = secrets.token_urlsafe(32)
            SESSIONS[sid] = {"user_id": user["id"], "username": user["username"], "role": "user"}
            db.execute("INSERT INTO user_sessions(user_id,role,started_at) VALUES(?,?,?)", (user["id"], "user", now()))
        return self.redirect("/home", sid)

    def register(self, error: str = ""):
        body = f"""<main class="auth-bg"><form class="auth-card" method="post"><h1>Create User Account</h1>{'<div class="error">'+error+'</div>' if error else ''}<div class="field"><label>Username</label><input name="username" required></div><div class="field"><label>Password</label><input name="password" type="password" required></div><button class="btn" style="width:100%">Create Account</button><div class="hint"><a href="/login/user">Back to user login</a></div></form></main>"""
        return self.send(page("Register", body))

    def register_admin(self, error: str = ""):
        body = f"""<main class="auth-bg"><form class="auth-card" method="post"><h1>Create Admin Account</h1>{'<div class="error">'+error+'</div>' if error else ''}<div class="field"><label>Username</label><input name="username" required></div><div class="field"><label>Password</label><input name="password" type="password" required></div><button class="btn" style="width:100%">Create Account</button><div class="hint"><a href="/login/admin">Back to admin login</a></div></form></main>"""
        return self.send(page("Create Admin", body))

    def create_user(self):
        data = self.form()
        try:
            with conn() as db:
                db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)", (data["username"], hash_password(data["password"]), "user", now()))
        except Exception:
            return self.register("Choose a different username.")
        return self.redirect("/login/user")

    def create_admin_account(self):
        data = self.form()
        try:
            with conn() as db:
                db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)", (data["username"], hash_password(data["password"]), "admin", now()))
        except Exception:
            return self.register_admin("Choose a different username.")
        return self.redirect("/login/admin")

    def setup_admin(self, error: str = ""):
        body = f"""<main class="auth-bg"><form class="auth-card" method="post"><h1>Create First Admin</h1>{'<div class="error">'+error+'</div>' if error else ''}<div class="field"><label>Username</label><input name="username" required></div><div class="field"><label>Password</label><input name="password" type="password" required></div><button class="btn" style="width:100%">Create Admin</button></form></main>"""
        return self.send(page("Setup Admin", body))

    def create_admin(self):
        data = self.form()
        with conn() as db:
            exists = db.execute("SELECT COUNT(*) c FROM users WHERE role='admin'").fetchone()["c"]
            if not exists:
                db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)", (data["username"], hash_password(data["password"]), "admin", now()))
        return self.redirect("/login/admin")

    def home(self):
        s = self.require("user")
        if not s:
            return
        chips = "".join(f'<button class="category" data-category="{esc(c)}">{esc(c)}</button>' for c in CATEGORIES)
        body = f"""<header class="topbar"><div class="brand">TradeTalk AI</div><nav><span class="muted">{esc(s['username'])}</span> <a class="btn secondary" href="/logout">Logout</a></nav></header><main class="page"><h1 class="home-title">Find a product and negotiate the price</h1><form class="search" id="searchForm"><input id="searchInput" placeholder="Search any product: shoes, phone, groceries, beauty products, kitchen items..."><button class="btn">Search</button></form><section class="categories">{chips}</section><section class="grid" id="grid"></section></main><script>
const grid=document.getElementById('grid'),input=document.getElementById('searchInput');
function e(v){{return String(v).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}}[c]))}}
async function load(p={{}}){{const u=new URL('/api/products',location.origin);if(p.q)u.searchParams.set('q',p.q);if(p.category)u.searchParams.set('category',p.category);grid.innerHTML='<p class="muted">Loading products...</p>';const d=await(await fetch(u)).json();grid.innerHTML=d.products.map((x,i)=>`<article class="product-card"><img src="${{x.image_url}}" alt="${{e(x.name)}}" data-fallback="${{x.fallback_image_url}}" data-final="${{x.category_image_url}}" onerror="if(!this.dataset.fallbackUsed){{this.dataset.fallbackUsed='1';this.src=this.dataset.fallback;}}else{{this.onerror=null;this.src=this.dataset.final;}}"><div class="product-body"><div class="product-name">${{e(x.name)}}</div><div class="muted">${{e(x.category)}}</div><div class="price">${{e(x.price_display)}}</div><button class="btn n" data-i="${{i}}">Negotiate</button></div></article>`).join('');grid.querySelectorAll('.n').forEach(b=>b.onclick=()=>start(d.products[Number(b.dataset.i)]));}}
async function start(product){{const d=await(await fetch('/api/start-negotiation',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(product)}})).json();location.href=d.url;}}
document.getElementById('searchForm').onsubmit=ev=>{{ev.preventDefault();load({{q:input.value.trim()||'popular products'}})}};
document.querySelectorAll('.category').forEach(b=>b.onclick=()=>{{input.value='';load({{category:b.dataset.category}})}});
load({{category:'Electronics'}});
</script>"""
        return self.send(page("Home", body))

    def api_products(self, parsed):
        if not self.require("user"):
            return
        q = parse_qs(parsed.query)
        products = generate_products(q.get("q", [""])[0], q.get("category", [""])[0])
        return self.send(json.dumps({"products": products}).encode(), content_type="application/json")

    def start_negotiation(self):
        s = self.require("user")
        if not s:
            return
        p = self.json_body()
        list_price = float(p["price"])
        min_price = round(list_price * (det(p["name"], 70, 85) / 100), 2)
        offer = round(list_price * 0.96, 2)
        transcript = [{"sender": "ai", "message": f"Welcome. The list price is {money(list_price)}, but I can start at {money(offer)}. What price did you have in mind?"}]
        with conn() as db:
            cur = db.execute("INSERT INTO negotiations(user_id,product_name,category,image_url,list_price,min_price,current_offer,status,transcript,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)", (s["user_id"], p["name"], p["category"], p["image_url"], list_price, min_price, offer, "active", json.dumps(transcript), now()))
            nid = cur.lastrowid
            db.execute("INSERT INTO messages(negotiation_id,sender,message,created_at) VALUES(?,?,?,?)", (nid, "ai", transcript[0]["message"], now()))
        return self.send(json.dumps({"url": f"/negotiate/{nid}"}).encode(), content_type="application/json")

    def negotiation_page(self, nid: int):
        s = self.require("user")
        if not s:
            return
        with conn() as db:
            n = db.execute("SELECT * FROM negotiations WHERE id=? AND user_id=?", (nid, s["user_id"])).fetchone()
        if not n:
            return self.redirect("/home")
        if n["status"] == "accepted":
            return self.redirect(f"/deal-accepted/{nid}")
        if n["status"] == "rejected":
            return self.redirect(f"/deal-rejected/{nid}")
        messages = "".join(f'<div class="bubble {esc(m["sender"])}">{esc(m["message"])}</div>' for m in json.loads(n["transcript"]))
        body = f"""<header class="topbar"><div class="brand">TradeTalk AI</div><nav><a class="btn secondary" href="/home">Back</a> <a class="btn secondary" href="/logout">Logout</a></nav></header><main class="page"><section class="chat-layout"><aside class="side"><img src="{esc(n['image_url'])}"><div><h2>{esc(n['product_name'])}</h2><p class="muted">{esc(n['category'])}</p><p><b>List price:</b> {money(n['list_price'])}</p><p><b>Current offer:</b> <span id="offer">{money(n['current_offer'])}</span></p></div></aside><section class="chat"><div class="chat-head"><b>AI Seller Negotiation</b><span class="muted" id="sent">Sentiment: Neutral</span></div><div class="stream" id="stream">{messages}</div><form class="chat-form" id="form"><input id="msg" placeholder="Type your counter-offer or message..." required><button class="btn">Send</button></form></section></section></main><script>
const stream=document.getElementById('stream'),msg=document.getElementById('msg');
function b(c,t){{const d=document.createElement('div');d.className='bubble '+c;d.textContent=t;stream.appendChild(d);stream.scrollTop=stream.scrollHeight;}}
document.getElementById('form').onsubmit=async ev=>{{ev.preventDefault();const m=msg.value.trim();if(!m)return;msg.value='';b('user',m);const d=await(await fetch('/api/negotiate/{nid}',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{message:m}})}})).json();document.getElementById('sent').textContent='Sentiment: '+d.sentiment_label;document.getElementById('offer').textContent=d.offer_display;b('ai',d.reply);if(d.redirect)setTimeout(()=>location.href=d.redirect,650);}};
</script>"""
        return self.send(page("Negotiate", body))

    def api_negotiate(self, nid: int):
        s = self.require("user")
        if not s:
            return
        message = self.json_body().get("message", "")
        with conn() as db:
            n = db.execute("SELECT * FROM negotiations WHERE id=? AND user_id=?", (nid, s["user_id"])).fetchone()
        if not n:
            return self.send(json.dumps({"reply": "Negotiation not found.", "redirect": "/home"}).encode(), content_type="application/json")
        label, score = sentiment(message)
        outcome = negotiate(n, message, label)
        transcript = json.loads(n["transcript"])
        transcript += [{"sender": "user", "message": message, "sentiment": label}, {"sender": "ai", "message": outcome["reply"]}]
        final = outcome["offer"] if outcome["status"] == "accepted" else None
        discount = round((1 - final / float(n["list_price"])) * 100, 2) if final else 0
        with conn() as db:
            db.execute("INSERT INTO messages(negotiation_id,sender,message,sentiment_score,sentiment_label,created_at) VALUES(?,?,?,?,?,?)", (nid, "user", message, score, label, now()))
            db.execute("INSERT INTO messages(negotiation_id,sender,message,created_at) VALUES(?,?,?,?)", (nid, "ai", outcome["reply"], now()))
            db.execute("UPDATE negotiations SET current_offer=?,status=?,final_price=COALESCE(?,final_price),discount=?,sentiment_score=?,sentiment_label=?,transcript=?,ended_at=CASE WHEN ?!='active' THEN ? ELSE ended_at END WHERE id=?", (outcome["offer"], outcome["status"], final, discount, score, label, json.dumps(transcript), outcome["status"], now(), nid))
        redirect = f"/deal-accepted/{nid}" if outcome["status"] == "accepted" else f"/deal-rejected/{nid}" if outcome["status"] == "rejected" else None
        return self.send(json.dumps({"reply": outcome["reply"], "sentiment_label": label, "offer_display": money(outcome["offer"]), "redirect": redirect}).encode(), content_type="application/json")

    def outcome(self, nid: int, accepted: bool):
        s = self.require("user")
        if not s:
            return
        with conn() as db:
            n = db.execute("SELECT * FROM negotiations WHERE id=? AND user_id=?", (nid, s["user_id"])).fetchone()
        heading = "Deal Accepted" if accepted else "Deal Rejected"
        text = f"Your negotiated price for <b>{esc(n['product_name'])}</b> is <b>{money(n['final_price'] or n['current_offer'])}</b>." if accepted else f"The negotiation for <b>{esc(n['product_name'])}</b> has ended."
        return self.send(page(heading, f"""<main class="status-page"><section class="status-card"><h1>{heading}</h1><p class="muted">{text}</p><a class="btn {'green' if accepted else ''}" href="/home">Continue Shopping</a></section></main>"""))

    def dashboard(self):
        s = self.require("admin")
        if not s:
            return
        with conn() as db:
            total_users = db.execute("SELECT COUNT(*) c FROM users WHERE role='user'").fetchone()["c"]
            sessions = db.execute("SELECT COUNT(*) c FROM user_sessions").fetchone()["c"]
            deals = db.execute("SELECT COUNT(*) c FROM negotiations WHERE status='accepted'").fetchone()["c"]
            avg_discount = db.execute("SELECT COALESCE(AVG(discount),0) v FROM negotiations WHERE status='accepted'").fetchone()["v"]
            avg_score = db.execute("SELECT COALESCE(AVG(sentiment_score),0) v FROM messages WHERE sender='user'").fetchone()["v"]
            sent = {r["sentiment_label"]: r["c"] for r in db.execute("SELECT sentiment_label,COUNT(*) c FROM messages WHERE sender='user' GROUP BY sentiment_label")}
            trends = list(db.execute("SELECT category,COUNT(*) c FROM negotiations GROUP BY category ORDER BY c DESC LIMIT 7"))
            recent = list(db.execute("SELECT n.product_name,n.category,n.status,n.discount,n.sentiment_label,u.username FROM negotiations n JOIN users u ON u.id=n.user_id ORDER BY n.id DESC LIMIT 8"))
        for label in ("Positive", "Neutral", "Negative"):
            sent.setdefault(label, 0)
        rows = "".join(f"<tr><td>{esc(r['username'])}</td><td>{esc(r['product_name'])}</td><td>{esc(r['category'])}</td><td>{esc(r['status']).title()}</td><td>{r['discount']:.1f}%</td><td>{esc(r['sentiment_label'])}</td></tr>" for r in recent) or "<tr><td colspan='6'>No activity yet.</td></tr>"
        labels = [r["category"] for r in trends] or CATEGORIES[:4]
        counts = [r["c"] for r in trends] or [0, 0, 0, 0]
        body = f"""<div class="dash"><header class="topbar"><div class="brand">TradeTalk AI Admin</div><nav><span class="muted">{esc(s['username'])}</span> <a class="btn secondary" href="/logout">Logout</a></nav></header><main class="page"><section class="kpis"><div class="kpi"><span>Total users</span><strong>{total_users}</strong></div><div class="kpi"><span>Total sessions</span><strong>{sessions}</strong></div><div class="kpi"><span>Deals completed</span><strong>{deals}</strong></div><div class="kpi"><span>Average discount</span><strong>{avg_discount:.1f}%</strong></div><div class="kpi"><span>Average score</span><strong>{avg_score:.2f}</strong></div></section><section class="charts"><div class="chart"><h3>Sentiment distribution</h3><canvas id="sentimentChart"></canvas></div><div class="chart"><h3>Product/category trends</h3><canvas id="categoryChart"></canvas></div></section><section class="chart" style="margin-top:18px"><h3>Recent negotiations</h3><table><thead><tr><th>User</th><th>Product</th><th>Category</th><th>Status</th><th>Discount</th><th>Sentiment</th></tr></thead><tbody>{rows}</tbody></table></section></main></div><script>
new Chart(document.getElementById('sentimentChart'),{{type:'doughnut',data:{{labels:{json.dumps(list(sent.keys()))},datasets:[{{data:{json.dumps(list(sent.values()))},backgroundColor:['#22c55e','#60a5fa','#f87171'],borderWidth:0}}]}},options:{{plugins:{{legend:{{position:'bottom'}}}}}}}});
new Chart(document.getElementById('categoryChart'),{{type:'bar',data:{{labels:{json.dumps(labels)},datasets:[{{data:{json.dumps(counts)},backgroundColor:'#7c3aed',borderRadius:6}}]}},options:{{plugins:{{legend:{{display:false}}}},scales:{{y:{{beginAtZero:true,ticks:{{precision:0}}}}}}}}}});
</script>"""
        return self.send(page("Admin Dashboard", body, chart=True))


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("TRADETALK_PORT", "5000"))
    print(f"TradeTalk AI preview: http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
