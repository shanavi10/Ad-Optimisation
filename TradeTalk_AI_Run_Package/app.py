from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
from datetime import datetime
from functools import wraps
from unicodedata import name
from urllib.parse import quote_plus

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

try:
    from textblob import TextBlob
except Exception:  # TextBlob is optional at runtime; the lexicon fallback keeps the app working.
    TextBlob = None


APP_TITLE = "TradeTalk AI"
DATABASE = "tradetalk_ai.sqlite3"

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

PRODUCT_ADJECTIVES = [
    "Essential",
    "Premium",
    "Smart",
    "Eco",
    "Urban",
    "Classic",
    "Pro",
    "Signature",
    "Everyday",
    "Elite",
    "Compact",
    "Deluxe",
]

PRODUCT_SUFFIXES = [
    "Set",
    "Pack",
    "Edition",
    "Bundle",
    "Series",
    "Kit",
    "Plus",
    "Max",
]

POSITIVE_WORDS = {
    "accept",
    "accepted",
    "agree",
    "amazing",
    "awesome",
    "buy",
    "deal",
    "fair",
    "fine",
    "good",
    "great",
    "happy",
    "interested",
    "like",
    "love",
    "nice",
    "okay",
    "perfect",
    "please",
    "thanks",
    "yes",
}

NEGATIVE_WORDS = {
    "bad",
    "boring",
    "costly",
    "dislike",
    "expensive",
    "hate",
    "high",
    "no",
    "poor",
    "reject",
    "rejected",
    "terrible",
    "worse",
    "worst",
}

EXIT_PHRASES = [
    "i don't like this product",
    "i do not like this product",
    "no deal",
    "not interested",
]


app = Flask(__name__)
app.secret_key = "change-this-secret-key-for-production"


def now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'admin')),
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                started_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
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
                ended_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                negotiation_id INTEGER NOT NULL,
                sender TEXT NOT NULL,
                message TEXT NOT NULL,
                sentiment_score REAL DEFAULT 0,
                sentiment_label TEXT DEFAULT 'Neutral',
                created_at TEXT NOT NULL,
                FOREIGN KEY(negotiation_id) REFERENCES negotiations(id)
            );
            """
        )


def has_admin() -> bool:
    with db() as conn:
        row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role='admin'").fetchone()
    return bool(row["c"])


def log_activity(action: str, detail: str = "", user_id: int | None = None) -> None:
    uid = user_id if user_id is not None else session.get("user_id")
    with db() as conn:
        conn.execute(
            "INSERT INTO activities (user_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
            (uid, action, detail, now_iso()),
        )


def role_required(role: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get("role") != role:
                if session.get("role") == "admin":
                    return redirect(url_for("admin_dashboard"))
                if session.get("role") == "user":
                    return redirect(url_for("home"))
                return redirect(url_for("index"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def classify_sentiment(text: str) -> tuple[str, float]:
    if TextBlob is not None:
        polarity = float(TextBlob(text).sentiment.polarity)
        if polarity > 0.12:
            return "Positive", polarity
        if polarity < -0.12:
            return "Negative", polarity
        return "Neutral", polarity

    words = re.findall(r"[a-z']+", text.lower())
    if not words:
        return "Neutral", 0.0

    score = 0
    for word in words:
        if word in POSITIVE_WORDS:
            score += 1
        if word in NEGATIVE_WORDS:
            score -= 1

    normalized = max(-1.0, min(1.0, score / max(3, len(words) / 2)))
    if normalized > 0.15:
        return "Positive", normalized
    if normalized < -0.15:
        return "Negative", normalized
    return "Neutral", normalized


def clean_money(value: float) -> str:
    return f"Rs{value:,.2f}"


def deterministic_int(seed: str, low: int, high: int) -> int:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return low + (int(digest[:8], 16) % (high - low + 1))


def infer_category(query: str) -> str:
    q = query.lower()
    keyword_map = {
        "Electronics": ["phone", "laptop", "headphone", "watch", "speaker", "camera", "tablet", "charger"],
        "Fashion": ["shoe", "dress", "shirt", "jeans", "jacket", "sneaker", "kurta", "hoodie"],
        "Accessories": ["wallet", "bag", "sunglasses", "belt", "cap", "handbag", "backpack"],
        "Sports": ["ball", "bat", "racket", "gym", "fitness", "yoga", "sports", "cycle"],
        "Groceries": ["rice", "coffee", "tea", "fruit", "snack", "grocery", "oil", "cereal"],
        "Beauty & Personal Care": ["beauty", "skin", "serum", "makeup", "lotion", "shampoo", "hair"],
        "Home & Kitchen": ["kitchen", "lamp", "sofa", "chair", "cookware", "air fryer", "mixer", "home"],
    }
    for category, keywords in keyword_map.items():
        if any(k in q for k in keywords):
            return category
    return random.choice(CATEGORIES)


def image_key_for(product_name: str, category: str, base_term: str) -> str:
    haystack = f"{product_name} {base_term}".lower()
    for keyword, key in PRODUCT_IMAGE_ALIASES:
        if keyword in haystack:
            return key
    return category if category in IMAGE_POOLS else "home"


def image_url_for(keys: str | list[str], signature: int, used: set[str] | None = None, avoid: set[str] | None = None) -> str:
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
    selected_category = category if category in CATEGORIES else ""
    terms = CATEGORY_TERMS.get(selected_category, [])

    if query.strip():
        base_terms = [query.strip()]
        inferred = selected_category or infer_category(query)
    else:
        inferred = selected_category or "Electronics"
        base_terms = terms or CATEGORY_TERMS[inferred]

    products = []
    used_primary_images: set[str] = set()
    used_fallback_images: set[str] = set()
    used_final_images: set[str] = set()
    for i in range(12):
        base = base_terms[i % len(base_terms)]
        cat = selected_category or infer_category(base)
        adjective = PRODUCT_ADJECTIVES[(i + deterministic_int(base, 0, 99)) % len(PRODUCT_ADJECTIVES)]
        suffix = PRODUCT_SUFFIXES[(i * 3 + deterministic_int(base, 0, 99)) % len(PRODUCT_SUFFIXES)]
        readable = base.title()
        name = f"{adjective} {readable} {suffix}"
        if query.strip() and i:
            name = f"{adjective} {query.strip().title()} {suffix}"

        price_floor, price_ceiling = {
            "Electronics": (49, 1599),
            "Fashion": (19, 299),
            "Accessories": (14, 249),
            "Sports": (15, 599),
            "Groceries": (5, 99),
            "Beauty & Personal Care": (8, 199),
            "Home & Kitchen": (20, 899),
        }.get(cat, (15, 499))

        price = deterministic_int(f"{name}:{cat}", price_floor * 100, price_ceiling * 100) / 100 
        lock = deterministic_int(f"{name}:{i}", 1000, 999999)
        image_key = image_key_for(name, cat, base)
        image_keys = [image_key] + [key for key in CATEGORY_IMAGE_KEYS.get(cat, [cat]) if key != image_key]
        products.append(
            {
                "id": hashlib.md5(f"{name}:{price}:{cat}".encode("utf-8")).hexdigest()[:12],
                "name": name,
                "price": round(price, 2),
                "price_display": f"Rs{clean_money(price)}",
                "category": cat,
                "image_url": image_url_for(image_keys, lock + i, used_primary_images),
                "fallback_image_url": image_url_for(list(reversed(image_keys)), lock + i + 17, used_fallback_images, used_primary_images),
                "category_image_url": image_url_for(CATEGORY_IMAGE_KEYS.get(cat, [cat]), lock + i + 37, used_final_images, used_primary_images | used_fallback_images),
            }
        )

    return products


def negotiate_reply(negotiation: sqlite3.Row, message: str, sentiment_label: str, sentiment_score: float):
    text = message.lower().strip()
    list_price = float(negotiation["list_price"])
    min_price = float(negotiation["min_price"])
    current_offer = float(negotiation["current_offer"])

    if any(phrase in text for phrase in EXIT_PHRASES):
        return {
            "status": "rejected",
            "offer": current_offer,
            "reply": "No problem. I have ended this negotiation for you.",
            "redirect": url_for("deal_rejected", negotiation_id=negotiation["id"]),
        }

    if re.search(r"\b(accept|accepted|deal|yes|buy|confirm|okay|ok)\b", text):
        return {
            "status": "accepted",
            "offer": current_offer,
            "reply": f"Excellent. I can confirm the deal at {clean_money(current_offer)}.",
            "redirect": url_for("deal_accepted", negotiation_id=negotiation["id"]),
        }

    numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]
    requested_price = numbers[0] if numbers else None

    base_step = list_price * 0.045
    if sentiment_label == "Positive":
        step = base_step * 0.85
    elif sentiment_label == "Negative":
        step = base_step * 1.2
    else:
        step = base_step

    if requested_price is not None:
        if requested_price >= current_offer * 0.985:
            return {
                "status": "accepted",
                "offer": current_offer,
                "reply": f"That works. I can close this deal at {clean_money(current_offer)}.",
                "redirect": url_for("deal_accepted", negotiation_id=negotiation["id"]),
            }
        if requested_price >= min_price:
            seller_offer = max(requested_price, min_price)
            return {
                "status": "active",
                "offer": seller_offer,
                "reply": f"I can meet you there at {clean_money(seller_offer)}. Say 'accept' if you want to finalize.",
                "redirect": None,
            }

    next_offer = max(min_price, current_offer - step)
    if abs(next_offer - current_offer) < 0.01:
        reply = (
            f"{clean_money(min_price)} is my absolute best price. "
            "I cannot go lower, but I can reserve it for you now."
        )
    elif requested_price and requested_price < min_price:
        reply = (
            f"I understand the budget, but that is below my limit. "
            f"The best I can responsibly offer is {clean_money(next_offer)}."
        )
    else:
        reply = (
            f"I can improve the offer to {clean_money(next_offer)}. "
            "It keeps the product margin healthy while giving you a real discount."
        )

    return {"status": "active", "offer": next_offer, "reply": reply, "redirect": None}


def save_message(negotiation_id: int, sender: str, message: str, label: str = "Neutral", score: float = 0.0) -> None:
    with db() as conn:
        conn.execute(
            """
            INSERT INTO messages (negotiation_id, sender, message, sentiment_label, sentiment_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (negotiation_id, sender, message, label, score, now_iso()),
        )


BASE_CSS = """
<style>
    :root {
        --ink: #172033;
        --muted: #687083;
        --line: #e6e9f2;
        --paper: #ffffff;
        --bg: #f6f8fc;
        --blue: #2563eb;
        --purple: #7c3aed;
        --green: #0f9f6e;
        --red: #dc2626;
        --shadow: 0 18px 45px rgba(23, 32, 51, .12);
    }
    * { box-sizing: border-box; }
    body {
        margin: 0;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        color: var(--ink);
        background: var(--bg);
    }
    a { color: inherit; text-decoration: none; }
    button, input { font: inherit; }
    .topbar {
        height: 68px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 34px;
        background: rgba(255,255,255,.92);
        border-bottom: 1px solid var(--line);
        position: sticky;
        top: 0;
        z-index: 20;
        backdrop-filter: blur(14px);
    }
    .brand { font-weight: 800; letter-spacing: 0; font-size: 20px; }
    .nav-actions { display: flex; gap: 12px; align-items: center; color: var(--muted); }
    .btn {
        border: 0;
        border-radius: 8px;
        padding: 11px 16px;
        cursor: pointer;
        background: var(--ink);
        color: white;
        font-weight: 700;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        min-height: 42px;
    }
    .btn.secondary { background: #eef2ff; color: #334155; }
    .btn.blue { background: var(--blue); }
    .btn.green { background: var(--green); }
    .btn.red { background: var(--red); }
    .btn.full { width: 100%; }
    .page { max-width: 1180px; margin: 0 auto; padding: 34px 22px 56px; }
    .auth-bg {
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 26px;
        background:
            linear-gradient(115deg, rgba(11,18,32,.76), rgba(38,45,72,.42)),
            url('https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=1800&q=80') center/cover fixed;
    }
    .auth-card {
        width: min(430px, 100%);
        background: rgba(255,255,255,.95);
        border: 1px solid rgba(255,255,255,.45);
        border-radius: 8px;
        padding: 30px;
        box-shadow: var(--shadow);
    }
    .auth-card h1 { margin: 0 0 8px; font-size: 30px; letter-spacing: 0; }
    .auth-card p { margin: 0 0 22px; color: var(--muted); line-height: 1.5; }
    .field { margin-bottom: 15px; }
    .field label { display: block; font-weight: 700; margin-bottom: 7px; font-size: 14px; }
    .field input {
        width: 100%;
        padding: 13px 14px;
        border: 1px solid #cfd5e3;
        border-radius: 8px;
        background: white;
        outline: none;
    }
    .field input:focus { border-color: var(--blue); box-shadow: 0 0 0 4px rgba(37,99,235,.13); }
    .hint { color: var(--muted); font-size: 14px; margin-top: 14px; }
    .error { color: #b91c1c; background: #fef2f2; border: 1px solid #fecaca; padding: 10px; border-radius: 8px; margin-bottom: 14px; }
    .role-shell {
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 28px;
        background:
            linear-gradient(120deg, rgba(7, 18, 38, .72), rgba(30, 41, 59, .34)),
            url('https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?auto=format&fit=crop&w=1800&q=80') center/cover fixed;
    }
    .role-panel {
        width: min(760px, 100%);
        color: white;
        text-align: center;
    }
    .role-panel h1 { font-size: clamp(36px, 7vw, 66px); margin: 0 0 12px; letter-spacing: 0; }
    .role-panel p { margin: 0 auto 30px; color: rgba(255,255,255,.82); max-width: 650px; line-height: 1.6; }
    .role-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .role-card {
        background: rgba(255,255,255,.94);
        color: var(--ink);
        border-radius: 8px;
        padding: 26px;
        text-align: left;
        border: 1px solid rgba(255,255,255,.5);
        box-shadow: var(--shadow);
        transition: transform .18s ease, box-shadow .18s ease;
    }
    .role-card:hover { transform: translateY(-3px); box-shadow: 0 22px 50px rgba(0,0,0,.2); }
    .role-card strong { display: block; font-size: 22px; margin-bottom: 8px; }
    .role-card span { display: block; color: var(--muted); line-height: 1.5; }
    .home-title { text-align: center; font-size: clamp(28px, 4vw, 46px); margin: 18px 0 24px; letter-spacing: 0; white-space: nowrap; }
    .search-wrap {
        display: flex;
        gap: 10px;
        width: min(760px, 100%);
        margin: 0 auto 28px;
    }
    .search-wrap input {
        flex: 1;
        min-width: 0;
        border: 1px solid #cfd5e3;
        border-radius: 8px;
        padding: 15px 16px;
        outline: none;
        background: white;
    }
    .categories {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 12px;
        margin: 0 0 28px;
    }
    .category-chip {
        border: 1px solid var(--line);
        background: white;
        border-radius: 8px;
        padding: 14px;
        font-weight: 750;
        cursor: pointer;
        text-align: center;
    }
    .category-chip.active { border-color: var(--blue); color: var(--blue); background: #eff6ff; }
    .product-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
        gap: 18px;
    }
    .product-card {
        background: white;
        border: 1px solid var(--line);
        border-radius: 8px;
        overflow: hidden;
        display: flex;
        min-height: 390px;
        flex-direction: column;
    }
    .product-card img {
        width: 100%;
        aspect-ratio: 4 / 3;
        object-fit: cover;
        background: #edf2f7;
    }
    .product-body { padding: 15px; display: flex; flex: 1; flex-direction: column; gap: 9px; }
    .product-name { font-weight: 800; line-height: 1.35; min-height: 44px; }
    .product-meta { color: var(--muted); font-size: 14px; }
    .product-price { font-weight: 900; font-size: 22px; margin-top: auto; }
    .chat-layout { display: grid; grid-template-columns: 310px 1fr; gap: 18px; align-items: start; }
    .side-panel, .chat-panel, .kpi, .chart-panel, .summary-panel {
        background: white;
        border: 1px solid var(--line);
        border-radius: 8px;
        box-shadow: 0 10px 24px rgba(23,32,51,.06);
    }
    .side-panel { overflow: hidden; }
    .side-panel img { width: 100%; aspect-ratio: 4/3; object-fit: cover; display: block; }
    .side-panel .content { padding: 16px; }
    .chat-panel { min-height: 620px; display: flex; flex-direction: column; overflow: hidden; }
    .chat-header { padding: 17px 20px; border-bottom: 1px solid var(--line); display: flex; justify-content: space-between; gap: 12px; }
    .chat-stream { flex: 1; padding: 20px; overflow: auto; display: flex; flex-direction: column; gap: 12px; }
    .bubble { max-width: min(72%, 700px); padding: 12px 14px; border-radius: 8px; line-height: 1.48; }
    .bubble.ai { background: #eef2ff; align-self: flex-start; }
    .bubble.user { background: #172033; color: white; align-self: flex-end; }
    .chat-form { display: flex; gap: 10px; border-top: 1px solid var(--line); padding: 14px; }
    .chat-form input { flex: 1; min-width: 0; border: 1px solid #cfd5e3; border-radius: 8px; padding: 12px 14px; }
    .status-page {
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 24px;
        background: #f7f9fd;
    }
    .status-card {
        background: white;
        border: 1px solid var(--line);
        border-radius: 8px;
        padding: 34px;
        max-width: 560px;
        text-align: center;
        box-shadow: var(--shadow);
    }
    .status-card h1 { margin: 0 0 10px; font-size: 36px; }
    .status-card p { color: var(--muted); line-height: 1.6; }
    .dashboard-bg { background: linear-gradient(135deg, #f8fbff, #f4f0ff); min-height: 100vh; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 18px; }
    .kpi { padding: 18px; }
    .kpi span { color: var(--muted); font-size: 14px; }
    .kpi strong { display: block; margin-top: 8px; font-size: 30px; }
    .charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .chart-panel, .summary-panel { padding: 18px; }
    .chart-panel h3, .summary-panel h3 { margin: 0 0 16px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; border-bottom: 1px solid var(--line); padding: 11px 8px; font-size: 14px; }
    th { color: var(--muted); font-weight: 800; }
    @media (max-width: 780px) {
        .role-actions, .chat-layout, .charts { grid-template-columns: 1fr; }
        .home-title { white-space: normal; }
        .topbar { padding: 0 18px; }
        .search-wrap { flex-direction: column; }
        .bubble { max-width: 90%; }
    }
</style>
"""


def layout(title: str, body: str, include_chart: bool = False) -> str:
    chart_script = '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>' if include_chart else ""
    return f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>{title}</title>
        {BASE_CSS}
        {chart_script}
    </head>
    <body>{body}</body>
    </html>
    """


@app.route("/")
def index():
    if session.get("role") == "user":
        return redirect(url_for("home"))
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    body = """
    <main class="role-shell">
        <section class="role-panel">
            <h1>TradeTalk AI</h1>
            <p>Search realistic products, negotiate with an AI seller, and track every deal through a professional analytics dashboard.</p>
            <div class="role-actions">
                <a class="role-card" href="/login/user">
                    <strong>Login as User</strong>
                    <span>Browse categories, search products, and negotiate prices in real time.</span>
                </a>
                <a class="role-card" href="/login/admin">
                    <strong>Login as Admin</strong>
                    <span>Open the separated dashboard for users, sessions, deals, discounts, and sentiment.</span>
                </a>
            </div>
        </section>
    </main>
    """
    return render_template_string(layout("TradeTalk AI", body))


def auth_page(role: str, error: str = ""):
    is_admin = role == "admin"
    register_link = ""
    admin_setup = ""
    if not is_admin:
        register_link = '<div class="hint">New here? <a href="/register"><strong>Create a user account</strong></a></div>'
    else:
        register_link = '<div class="hint">Need admin access? <a href="/register/admin"><strong>Create admin account</strong></a></div>'
        if not has_admin():
            admin_setup = '<div class="hint">No admin account exists yet. You can create one below.</div>'
    title = "Admin Login" if is_admin else "User Login"
    body = f"""
    <main class="auth-bg">
        <form class="auth-card" method="post">
            <h1>{title}</h1>
            <p>Enter your credentials to continue to your {role} workspace.</p>
            {'<div class="error">' + error + '</div>' if error else ''}
            <div class="field">
                <label>Username</label>
                <input name="username" autocomplete="username" required>
            </div>
            <div class="field">
                <label>Password</label>
                <input name="password" type="password" autocomplete="current-password" required>
            </div>
            <button class="btn blue full" type="submit">Login</button>
            {register_link}
            {admin_setup}
            <div class="hint"><a href="/">Back to role selection</a></div>
        </form>
    </main>
    """
    return render_template_string(layout(f"{title} | TradeTalk AI", body))


@app.route("/login/<role>", methods=["GET", "POST"])
def login(role: str):
    if role not in ("user", "admin"):
        return redirect(url_for("index"))
    if request.method == "GET":
        return auth_page(role)

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE username=? AND role=?", (username, role)).fetchone()

    if not user or not check_password_hash(user["password_hash"], password):
        return auth_page(role, "Invalid username or password.")

    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    with db() as conn:
        conn.execute(
            "INSERT INTO user_sessions (user_id, role, started_at) VALUES (?, ?, ?)",
            (user["id"], user["role"], now_iso()),
        )
    log_activity("login", f"{role} logged in", user["id"])
    return redirect(url_for("admin_dashboard" if role == "admin" else "home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 6:
            return register_page("Use at least 3 characters for username and 6 for password.")
        try:
            with db() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, 'user', ?)",
                    (username, generate_password_hash(password), now_iso()),
                )
            return redirect(url_for("login", role="user"))
        except sqlite3.IntegrityError:
            return register_page("That username is already taken.")
    return register_page()


@app.route("/register/admin", methods=["GET", "POST"])
def register_admin():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 8:
            return register_page("Use at least 3 characters for username and 8 for password.", role="admin")
        try:
            with db() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, 'admin', ?)",
                    (username, generate_password_hash(password), now_iso()),
                )
            return redirect(url_for("login", role="admin"))
        except sqlite3.IntegrityError:
            return register_page("That username is already taken.", role="admin")
    return register_page(role="admin")


def register_page(error: str = "", role: str = "user"):
    is_admin = role == "admin"
    heading = "Create Admin Account" if is_admin else "Create User Account"
    description = "Choose credentials for dashboard access." if is_admin else "Choose credentials for shopping and negotiation access."
    action = "/register/admin" if is_admin else "/register"
    back_link = "/login/admin" if is_admin else "/login/user"
    back_text = "Back to admin login" if is_admin else "Back to user login"
    body = f"""
    <main class="auth-bg">
        <form class="auth-card" method="post" action="{action}">
            <h1>{heading}</h1>
            <p>{description}</p>
            {'<div class="error">' + error + '</div>' if error else ''}
            <div class="field"><label>Username</label><input name="username" required></div>
            <div class="field"><label>Password</label><input name="password" type="password" required></div>
            <button class="btn blue full" type="submit">Create Account</button>
            <div class="hint"><a href="{back_link}">{back_text}</a></div>
        </form>
    </main>
    """
    return render_template_string(layout("Register | TradeTalk AI", body))


@app.route("/setup-admin", methods=["GET", "POST"])
def setup_admin():
    if has_admin():
        return redirect(url_for("login", role="admin"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if len(username) < 3 or len(password) < 8:
            return setup_admin_page("Use at least 3 characters for username and 8 for password.")
        with db() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, 'admin', ?)",
                (username, generate_password_hash(password), now_iso()),
            )
        return redirect(url_for("login", role="admin"))
    return setup_admin_page()


def setup_admin_page(error: str = ""):
    body = f"""
    <main class="auth-bg">
        <form class="auth-card" method="post">
            <h1>Create First Admin</h1>
            <p>This one-time setup creates the separated dashboard account.</p>
            {'<div class="error">' + error + '</div>' if error else ''}
            <div class="field"><label>Username</label><input name="username" required></div>
            <div class="field"><label>Password</label><input name="password" type="password" required></div>
            <button class="btn blue full" type="submit">Create Admin</button>
            <div class="hint"><a href="/login/admin">Back to admin login</a></div>
        </form>
    </main>
    """
    return render_template_string(layout("Setup Admin | TradeTalk AI", body))


@app.route("/logout")
def logout():
    log_activity("logout", "logged out")
    session.clear()
    return redirect(url_for("index"))


@app.route("/home")
@role_required("user")
def home():
    categories = "".join(f'<button class="category-chip" data-category="{c}">{c}</button>' for c in CATEGORIES)
    body = f"""
    <header class="topbar">
        <div class="brand">TradeTalk AI</div>
        <nav class="nav-actions">
            <span>{session.get("username")}</span>
            <a class="btn secondary" href="/logout">Logout</a>
        </nav>
    </header>
    <main class="page">
        <h1 class="home-title">Find a product and negotiate the price</h1>
        <form class="search-wrap" id="searchForm">
            <input id="searchInput" placeholder="Search any product: shoes, phone, groceries, beauty products, kitchen items..." autocomplete="off">
            <button class="btn blue" type="submit">Search</button>
        </form>
        <section class="categories" id="categories">{categories}</section>
        <section class="product-grid" id="productGrid"></section>
    </main>
    <script>
        const grid = document.getElementById('productGrid');
        const searchInput = document.getElementById('searchInput');
        const chips = Array.from(document.querySelectorAll('.category-chip'));
        let activeCategory = '';

        function escapeHtml(value) {{
            return String(value).replace(/[&<>"']/g, char => ({{
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#039;'
            }}[char]));
        }}

        async function loadProducts(params = {{}}) {{
            const url = new URL('/api/products', window.location.origin);
            if (params.q) url.searchParams.set('q', params.q);
            if (params.category) url.searchParams.set('category', params.category);
            grid.innerHTML = '<div class="product-meta">Loading products...</div>';
            const res = await fetch(url);
            const data = await res.json();
            grid.innerHTML = data.products.map((product, index) => `
                <article class="product-card">
                    <img src="${{product.image_url}}" alt="${{escapeHtml(product.name)}}" data-fallback="${{product.fallback_image_url}}" data-final="${{product.category_image_url}}" onerror="if(!this.dataset.fallbackUsed){{this.dataset.fallbackUsed='1';this.src=this.dataset.fallback;}}else{{this.onerror=null;this.src=this.dataset.final;}}">
                    <div class="product-body">
                        <div class="product-name">${{escapeHtml(product.name)}}</div>
                        <div class="product-meta">${{escapeHtml(product.category)}}</div>
                        <div class="product-price">${{escapeHtml("Rs"product.price_display)}}</div>
                        <button class="btn blue negotiate-btn" data-index="${{index}}">Negotiate</button>
                    </div>
                </article>
            `).join('');
            grid.querySelectorAll('.negotiate-btn').forEach(button => {{
                button.addEventListener('click', () => startNegotiation(data.products[Number(button.dataset.index)]));
            }});
        }}

        async function startNegotiation(product) {{
            const res = await fetch('/api/start-negotiation', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify(product)
            }});
            const data = await res.json();
            window.location.href = data.url;
        }}

        document.getElementById('searchForm').addEventListener('submit', event => {{
            event.preventDefault();
            activeCategory = '';
            chips.forEach(chip => chip.classList.remove('active'));
            loadProducts({{ q: searchInput.value.trim() || 'popular products' }});
        }});

        chips.forEach(chip => chip.addEventListener('click', () => {{
            activeCategory = chip.dataset.category;
            searchInput.value = '';
            chips.forEach(item => item.classList.toggle('active', item === chip));
            loadProducts({{ category: activeCategory }});
        }}));

        loadProducts({{ category: 'Electronics' }});
    </script>
    """
    return render_template_string(layout("Home | TradeTalk AI", body))


@app.route("/api/products")
@role_required("user")
def api_products():
    query = request.args.get("q", "")
    category = request.args.get("category", "")
    log_activity("product_search", query or category or "default")
    return jsonify({"products": generate_products(query, category)})


@app.route("/api/start-negotiation", methods=["POST"])
@role_required("user")
def start_negotiation():
    product = request.get_json(force=True)
    list_price = float(product["price"])
    min_ratio = deterministic_int(product["name"], 70, 85) / 100
    min_price = round(list_price * min_ratio, 2)
    opening_offer = round(list_price * 0.96, 2)
    transcript = [
        {
            "sender": "ai",
            "message": f"Welcome. The list price is {clean_money(list_price)}, but I can start at {clean_money(opening_offer)}. What price did you have in mind?",
        }
    ]
    with db() as conn:
        cur = conn.execute(
            """
            INSERT INTO negotiations (
                user_id, product_name, category, image_url, list_price, min_price, current_offer,
                status, transcript, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (
                session["user_id"],
                product["name"],
                product["category"],
                product["image_url"],
                list_price,
                min_price,
                opening_offer,
                json.dumps(transcript),
                now_iso(),
            ),
        )
        negotiation_id = cur.lastrowid
    save_message(negotiation_id, "ai", transcript[0]["message"])
    log_activity("negotiation_started", product["name"])
    return jsonify({"url": url_for("negotiate", negotiation_id=negotiation_id)})


@app.route("/negotiate/<int:negotiation_id>")
@role_required("user")
def negotiate(negotiation_id: int):
    with db() as conn:
        negotiation = conn.execute(
            "SELECT * FROM negotiations WHERE id=? AND user_id=?",
            (negotiation_id, session["user_id"]),
        ).fetchone()
    if not negotiation:
        return redirect(url_for("home"))
    if negotiation["status"] == "accepted":
        return redirect(url_for("deal_accepted", negotiation_id=negotiation_id))
    if negotiation["status"] == "rejected":
        return redirect(url_for("deal_rejected", negotiation_id=negotiation_id))

    transcript = json.loads(negotiation["transcript"] or "[]")
    messages = "".join(f'<div class="bubble {m["sender"]}">{m["message"]}</div>' for m in transcript)
    body = f"""
    <header class="topbar">
        <div class="brand">TradeTalk AI</div>
        <nav class="nav-actions">
            <a class="btn secondary" href="/home">Back to products</a>
            <a class="btn secondary" href="/logout">Logout</a>
        </nav>
    </header>
    <main class="page">
        <section class="chat-layout">
            <aside class="side-panel">
                <img src="{negotiation['image_url']}" alt="{negotiation['product_name']}">
                <div class="content">
                    <h2>{negotiation['product_name']}</h2>
                    <p class="product-meta">{negotiation['category']}</p>
                    <p><strong>List price:</strong> {clean_money(negotiation['list_price'])}</p>
                    <p><strong>Current offer:</strong> <span id="currentOffer">{clean_money(negotiation['current_offer'])}</span></p>
                </div>
            </aside>
            <section class="chat-panel">
                <div class="chat-header">
                    <strong>AI Seller Negotiation</strong>
                    <span class="product-meta" id="sentimentLabel">Sentiment: Neutral</span>
                </div>
                <div class="chat-stream" id="chatStream">{messages}</div>
                <form class="chat-form" id="chatForm">
                    <input id="messageInput" placeholder="Type your counter-offer or message..." autocomplete="off" required>
                    <button class="btn blue" type="submit">Send</button>
                </form>
            </section>
        </section>
    </main>
    <script>
        const chat = document.getElementById('chatStream');
        const form = document.getElementById('chatForm');
        const input = document.getElementById('messageInput');
        const sentimentLabel = document.getElementById('sentimentLabel');
        const currentOffer = document.getElementById('currentOffer');

        function addBubble(sender, message) {{
            const bubble = document.createElement('div');
            bubble.className = `bubble ${{sender}}`;
            bubble.textContent = message;
            chat.appendChild(bubble);
            chat.scrollTop = chat.scrollHeight;
        }}

        form.addEventListener('submit', async event => {{
            event.preventDefault();
            const message = input.value.trim();
            if (!message) return;
            input.value = '';
            addBubble('user', message);
            const res = await fetch('/api/negotiate/{negotiation_id}', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ message }})
            }});
            const data = await res.json();
            sentimentLabel.textContent = `Sentiment: ${{data.sentiment_label}}`;
            currentOffer.textContent = data.offer_display;
            addBubble('ai', data.reply);
            if (data.redirect) {{
                setTimeout(() => window.location.href = data.redirect, 650);
            }}
        }});
    </script>
    """
    return render_template_string(layout("Negotiate | TradeTalk AI", body))


@app.route("/api/negotiate/<int:negotiation_id>", methods=["POST"])
@role_required("user")
def api_negotiate(negotiation_id: int):
    message = request.get_json(force=True).get("message", "").strip()
    with db() as conn:
        negotiation = conn.execute(
            "SELECT * FROM negotiations WHERE id=? AND user_id=?",
            (negotiation_id, session["user_id"]),
        ).fetchone()
    if not negotiation or negotiation["status"] != "active":
        return jsonify({"reply": "This negotiation is no longer active.", "redirect": url_for("home")})

    sentiment_label, sentiment_score = classify_sentiment(message)
    outcome = negotiate_reply(negotiation, message, sentiment_label, sentiment_score)
    save_message(negotiation_id, "user", message, sentiment_label, sentiment_score)
    save_message(negotiation_id, "ai", outcome["reply"])

    transcript = json.loads(negotiation["transcript"] or "[]")
    transcript.extend(
        [
            {"sender": "user", "message": message, "sentiment": sentiment_label},
            {"sender": "ai", "message": outcome["reply"]},
        ]
    )

    final_price = None
    discount = 0.0
    ended_at = None
    if outcome["status"] in ("accepted", "rejected"):
        ended_at = now_iso()
    if outcome["status"] == "accepted":
        final_price = outcome["offer"]
        discount = round((1 - final_price / float(negotiation["list_price"])) * 100, 2)

    with db() as conn:
        conn.execute(
            """
            UPDATE negotiations
            SET current_offer=?, status=?, final_price=COALESCE(?, final_price), discount=?,
                sentiment_score=?, sentiment_label=?, transcript=?, ended_at=COALESCE(?, ended_at)
            WHERE id=?
            """,
            (
                outcome["offer"],
                outcome["status"],
                final_price,
                discount,
                sentiment_score,
                sentiment_label,
                json.dumps(transcript),
                ended_at,
                negotiation_id,
            ),
        )

    log_activity("negotiation_message", sentiment_label)
    return jsonify(
        {
            "reply": outcome["reply"],
            "status": outcome["status"],
            "sentiment_label": sentiment_label,
            "sentiment_score": sentiment_score,
            "offer": outcome["offer"],
            "offer_display": clean_money(outcome["offer"]),
            "redirect": outcome["redirect"],
        }
    )


@app.route("/deal-accepted/<int:negotiation_id>")
@role_required("user")
def deal_accepted(negotiation_id: int):
    with db() as conn:
        negotiation = conn.execute(
            "SELECT * FROM negotiations WHERE id=? AND user_id=?",
            (negotiation_id, session["user_id"]),
        ).fetchone()
    if not negotiation:
        return redirect(url_for("home"))
    body = f"""
    <main class="status-page">
        <section class="status-card">
            <h1>Deal Accepted</h1>
            <p>Your negotiated price for <strong>{negotiation['product_name']}</strong> is <strong>{clean_money(negotiation['final_price'] or negotiation['current_offer'])}</strong>.</p>
            <a class="btn green" href="/home">Continue Shopping</a>
        </section>
    </main>
    """
    return render_template_string(layout("Deal Accepted | TradeTalk AI", body))


@app.route("/deal-rejected/<int:negotiation_id>")
@role_required("user")
def deal_rejected(negotiation_id: int):
    with db() as conn:
        negotiation = conn.execute(
            "SELECT * FROM negotiations WHERE id=? AND user_id=?",
            (negotiation_id, session["user_id"]),
        ).fetchone()
    if not negotiation:
        return redirect(url_for("home"))
    body = f"""
    <main class="status-page">
        <section class="status-card">
            <h1>Deal Rejected</h1>
            <p>The negotiation for <strong>{negotiation['product_name']}</strong> has ended. You can search again or try another category.</p>
            <a class="btn blue" href="/home">Find Another Product</a>
        </section>
    </main>
    """
    return render_template_string(layout("Deal Rejected | TradeTalk AI", body))


@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    with db() as conn:
        total_users = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role='user'").fetchone()["c"]
        total_sessions = conn.execute("SELECT COUNT(*) AS c FROM user_sessions").fetchone()["c"]
        deals_completed = conn.execute("SELECT COUNT(*) AS c FROM negotiations WHERE status='accepted'").fetchone()["c"]
        avg_discount = conn.execute("SELECT COALESCE(AVG(discount), 0) AS v FROM negotiations WHERE status='accepted'").fetchone()["v"]
        avg_score = conn.execute("SELECT COALESCE(AVG(sentiment_score), 0) AS v FROM messages WHERE sender='user'").fetchone()["v"]
        sentiment_rows = conn.execute(
            "SELECT sentiment_label, COUNT(*) AS c FROM messages WHERE sender='user' GROUP BY sentiment_label"
        ).fetchall()
        trend_rows = conn.execute(
            "SELECT category, COUNT(*) AS c FROM negotiations GROUP BY category ORDER BY c DESC LIMIT 7"
        ).fetchall()
        recent = conn.execute(
            """
            SELECT n.product_name, n.category, n.status, n.discount, n.sentiment_label, u.username
            FROM negotiations n
            JOIN users u ON u.id=n.user_id
            ORDER BY n.id DESC LIMIT 8
            """
        ).fetchall()

    sentiment_data = {row["sentiment_label"]: row["c"] for row in sentiment_rows}
    for label in ("Positive", "Neutral", "Negative"):
        sentiment_data.setdefault(label, 0)

    trend_labels = [row["category"] for row in trend_rows] or CATEGORIES[:4]
    trend_counts = [row["c"] for row in trend_rows] or [0, 0, 0, 0]

    recent_rows = "".join(
        f"<tr><td>{r['username']}</td><td>{r['product_name']}</td><td>{r['category']}</td><td>{r['status'].title()}</td><td>{r['discount']:.1f}%</td><td>{r['sentiment_label']}</td></tr>"
        for r in recent
    )
    if not recent_rows:
        recent_rows = "<tr><td colspan='6'>No negotiation activity yet.</td></tr>"

    body = f"""
    <div class="dashboard-bg">
        <header class="topbar">
            <div class="brand">TradeTalk AI Admin</div>
            <nav class="nav-actions">
                <span>{session.get("username")}</span>
                <a class="btn secondary" href="/logout">Logout</a>
            </nav>
        </header>
        <main class="page">
            <section class="kpi-grid">
                <div class="kpi"><span>Total users</span><strong>{total_users}</strong></div>
                <div class="kpi"><span>Total sessions</span><strong>{total_sessions}</strong></div>
                <div class="kpi"><span>Deals completed</span><strong>{deals_completed}</strong></div>
                <div class="kpi"><span>Average discount</span><strong>{avg_discount:.1f}%</strong></div>
                <div class="kpi"><span>Average score</span><strong>{avg_score:.2f}</strong></div>
            </section>
            <section class="charts">
                <div class="chart-panel">
                    <h3>Sentiment distribution</h3>
                    <canvas id="sentimentChart" height="230"></canvas>
                </div>
                <div class="chart-panel">
                    <h3>Product/category trends</h3>
                    <canvas id="categoryChart" height="230"></canvas>
                </div>
            </section>
            <section class="summary-panel" style="margin-top:18px;">
                <h3>Recent negotiations</h3>
                <table>
                    <thead><tr><th>User</th><th>Product</th><th>Category</th><th>Status</th><th>Discount</th><th>Sentiment</th></tr></thead>
                    <tbody>{recent_rows}</tbody>
                </table>
            </section>
        </main>
    </div>
    <script>
        new Chart(document.getElementById('sentimentChart'), {{
            type: 'doughnut',
            data: {{
                labels: {json.dumps(list(sentiment_data.keys()))},
                datasets: [{{
                    data: {json.dumps(list(sentiment_data.values()))},
                    backgroundColor: ['#22c55e', '#60a5fa', '#f87171'],
                    borderWidth: 0
                }}]
            }},
            options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
        }});
        new Chart(document.getElementById('categoryChart'), {{
            type: 'bar',
            data: {{
                labels: {json.dumps(trend_labels)},
                datasets: [{{
                    label: 'Negotiations',
                    data: {json.dumps(trend_counts)},
                    backgroundColor: '#7c3aed',
                    borderRadius: 6
                }}]
            }},
            options: {{
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, ticks: {{ precision: 0 }} }} }}
            }}
        }});
    </script>
    """
    return render_template_string(layout("Admin Dashboard | TradeTalk AI", body, include_chart=True))


@app.errorhandler(404)
def not_found(_):
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
