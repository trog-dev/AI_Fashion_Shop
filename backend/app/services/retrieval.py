"""Hybrid retrieval: explicit constraints first, semantic and lexical ranking second."""
from __future__ import annotations
from dataclasses import dataclass
import re
import unicodedata
from decimal import Decimal, InvalidOperation

STOP = set("toi cho minh co khong ban va nen gi cua can muon tim mua hay giup tu van shop ben nao nay do mot voi nhung cai duoi tren toi da ngan sach gia size mau".split())
# Keep the original accents for colors (đen is not the word đến).
def folded(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def phrase(s: str) -> str:
    return " ".join(re.findall(r"\w+", folded(s)))

def accent_phrase(s: str) -> str:
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", s.lower())))

def contains(text: str, part: str) -> bool:
    return bool(part and (" " + part + " ") in (" " + text + " "))

def tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"\w+", folded(s)) if len(w) > 1 and not w.isdigit()} - STOP

MONEY = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)(?:\s*(?:trieu|nghin|ngan|dong|vnd|tr|k|d))?(?![\w.,])"
AMOUNT = re.compile(r"^\s*(\d[\d.,]*)\s*(trieu|nghin|ngan|dong|vnd|tr|k|d)?\s*$")

def number_money(raw: str, shared_unit: str | None = None) -> tuple[int | None, str | None]:
    m = AMOUNT.fullmatch(raw)
    if not m:
        return None, None
    num, explicit = m.groups()
    unit = explicit or shared_unit
    # 300.000 is a grouped VND amount, while 1,5 triệu is decimal.
    try:
        grouped = bool(re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num))
        value = Decimal(num.replace(".", "").replace(",", "") if grouped else num.replace(",", "."))
        if unit in {"trieu", "tr"}:
            value *= 1_000_000
        elif unit in {"nghin", "ngan", "k"}:
            value *= 1000
        elif unit is None and value < 1000:
            return None, explicit  # don't interpret size, quantity, or unclear amounts as prices
        v = int(value)
        return (v if 0 < v <= 100_000_000 else None), explicit
    except (InvalidOperation, ValueError, OverflowError):
        return None, explicit

def price_constraints(question: str) -> tuple[int | None, int | None, int | None]:
    t = folded(question)
    lo = hi = target = None
    # A range may share its trailing unit: "200-400k".
    for m in re.finditer(rf"(?<![\w.,])({MONEY})\s*(?:den|toi|[-–—])\s*({MONEY})", t):
        a, au = number_money(m.group(1))
        b, bu = number_money(m.group(2))
        if a is None and bu:
            a, _ = number_money(m.group(1), bu)
        if b is None and au:
            b, _ = number_money(m.group(2), au)
        if a is not None and b is not None and a <= b:
            lo, hi = a, b
            break
    # Explicit comparison operators; inclusive and exclusive thresholds differ by 1 VND.
    ops = r"khong (?:vuot qua|qua|hon|duoi)|toi da|toi thieu|it nhat|nho hon|it hon|re hon|lon hon|cao hon|duoi|tren|<=|>=|<|>"
    for m in re.finditer(rf"(?<!\w)({ops})\s*({MONEY})", t):
        op, raw = m.groups()
        v, _ = number_money(raw)
        if v is None:
            continue
        if op in {"duoi", "nho hon", "it hon", "re hon", "<"}:
            hi = min(hi, v-1) if hi is not None else v-1
        elif op in {"toi da", "khong qua", "khong hon", "khong vuot qua", "<="}:
            hi = min(hi, v) if hi is not None else v
        elif op in {"tren", "lon hon", "cao hon", ">"}:
            lo = max(lo, v+1) if lo is not None else v+1
        else:
            lo = max(lo, v) if lo is not None else v
    for m in re.finditer(rf"(?<!\w)({MONEY})\s+tro\s+(xuong|len)", t):
        v, _ = number_money(m.group(1))
        if v is not None:
            if m.group(2) == "xuong":
                hi = min(hi, v) if hi is not None else v
            else:
                lo = max(lo, v) if lo is not None else v
    if lo is None:
        m = re.search(rf"\b(?:gia tu|tu)\s*({MONEY})", t)
        if m:
            lo, _ = number_money(m.group(1))
    m = re.search(rf"\b(?:ngan sach|budget)(?:\s+(?:la|tam|khoang|cua minh))?\s*[:=]?\s*({MONEY})", t)
    if m and hi is None and lo is None:
        hi, _ = number_money(m.group(1))
    m = re.search(rf"\b(?:tam|khoang|quanh|gan)\s*({MONEY})", t)
    if m:
        target, _ = number_money(m.group(1))
    return lo, hi, target

SIZE = r"(?:XXXL|XXL|XXS|XL|XS|3XL|2XL|S|M|L|(?:[2-5]\d))"
SIZE_WORD = re.compile(rf"\b(?:size|co|kich thuoc)\s*[:=]?\s*({SIZE}(?:\s*(?:hoac|va|/|,)\s*{SIZE})*)(?!\w)", re.I)

def size_key(s: str) -> str:
    k = s.strip().upper()
    return {"2XL": "XXL", "3XL": "XXXL"}.get(k, k)

COMMON_COLORS = (
    "đen", "trắng", "kem", "be", "nâu", "xám", "đỏ", "hồng", "tím", "vàng", "cam",
    "xanh", "xanh navy", "xanh denim", "xanh lá", "xanh dương", "xanh rêu",
    "nâu đất", "trắng ngà", "hồng nhạt", "rêu", "navy", "ghi",
)

def longest_phrases_matches(text: str, candidates: set[str]) -> set[str]:
    hits = {p for p in candidates if contains(text, p)}
    return {p for p in hits if not any(p != other and contains(other, p) for other in hits)}

@dataclass(frozen=True)
class Constraints:
    min_price: int | None = None
    max_price: int | None = None
    target_price: int | None = None
    sizes: frozenset[str] = frozenset()
    colors: frozenset[str] = frozenset()
    category_names: frozenset[str] = frozenset()
    exact_ids: frozenset[int] = frozenset()

    @property
    def hard(self) -> bool:
        return self.min_price is not None or self.max_price is not None or bool(self.sizes or self.colors or self.category_names or self.exact_ids)

def parse_constraints(question: str, products: list[dict]) -> Constraints:
    t = phrase(question)
    at = accent_phrase(question)
    lo, hi, target = price_constraints(question)
    sizes = {
        size_key(v.group(0)) for m in SIZE_WORD.finditer(folded(question))
        for v in re.finditer(rf"(?<!\w){SIZE}(?!\w)", m.group(1), re.I)
    }
    # Avoid forcing constraints from a different garment in an outfit or a negative request.
    outfit = bool(re.search(r"\b(?:phoi (?:voi|cung)|mac (?:voi|cung)|ket hop voi|di cung|mix voi)\b", t))
    excluded = bool(re.search(r"\b(?:khong (?:muon|thich|lay|chon|can|mau|size|co|mac)|tru mau|ngoai mau|tranh mau)\b", t))
    category_names = {phrase(p["category"]) for p in products if p["category"]}
    exact_ids = {
        int(p["id"]) for p in products
        if len(phrase(p["name"])) >= 5 and contains(t, phrase(p["name"]))
    }
    categories = longest_phrases_matches(t, category_names) if not outfit and not excluded and not exact_ids else set()
    # Multi-category questions are often outfit questions, not hard product constraints.
    if len(categories) != 1:
        categories = set()
    colors = set()
    if not outfit and not excluded:
        known = {accent_phrase(c) for c in COMMON_COLORS}
        known.update(accent_phrase(v["color"]) for p in products for v in p["variants"] if v["color"])
        known.discard("")
        colors = longest_phrases_matches(at, known)
        # For unaccented questions, support explicit "mau den", etc.; avoid den ("đến" in price ranges).
        if not colors and ("mau " in t or at == t):
            loose = {folded(c): c for c in sorted(known)}
            hits = longest_phrases_matches(t, set(loose))
            if re.search(r"\d\s*(?:k|d|nghin|ngan|tr)?\s+den\s+\d", folded(question)):
                hits.discard("den")
            # Only use generic color word in unaccented questions when no ambiguous range.
            colors = {loose[x] for x in hits}
    if excluded or outfit:
        sizes = set()
    # A negated or relational garment title should not hard-limit the entire outfit.
    if outfit or excluded:
        exact_ids = set()
    return Constraints(lo, hi, target, frozenset(sizes), frozenset(colors), frozenset(categories), frozenset(exact_ids))

def allows_variant(v: dict, c: Constraints) -> bool:
    if v["stock"] <= 0:
        return False
    if c.sizes and size_key(v["size"]) not in c.sizes:
        return False
    color = phrase(v["color"])
    if c.colors and not any(color == phrase(wanted) or color.startswith(phrase(wanted)+" ") for wanted in c.colors):
        return False
    return True

def candidates_for(products: list[dict], c: Constraints) -> list[dict]:
    return [
        p for p in products if p["active"]
        and (not c.exact_ids or p["id"] in c.exact_ids)
        and (not c.category_names or phrase(p["category"]) in c.category_names)
        and (c.min_price is None or p["price"] >= c.min_price)
        and (c.max_price is None or p["price"] <= c.max_price)
        and any(allows_variant(v, c) for v in p["variants"])
    ]

def lexical_score(question: str, product: dict) -> float:
    q = tokens(question)
    if not q:
        return 0.0
    title = tokens(product["name"] + " " + product["category"])
    desc = tokens(product["description"])
    variant = tokens(" ".join(v["color"]+" "+v["size"] for v in product["variants"]))
    return (3*len(q & title) + len(q & (desc | variant))) / (4*len(q))

def rank(question: str, products: list[dict], index, limit: int = 4):
    constraints = parse_constraints(question, products)
    candidates = candidates_for(products, constraints)
    if not candidates:
        return [], constraints, 0
    similarities = index.scores(question, candidates)
    if len(similarities) != len(candidates):
        raise ValueError("Vector ranking size mismatch")
    lexical = [lexical_score(question, p) for p in candidates]
    # Cosine is the main signal; a bounded keyword bonus resolves close semantic scores.
    # Strong semantic matches without the user's literal words must remain competitive.
    def score(i: int) -> float:
        value = float(similarities[i]) + 0.18 * lexical[i]
        if constraints.target_price:
            distance = abs(candidates[i]["price"]-constraints.target_price)/max(constraints.target_price, 1)
            value += 0.035/(1+distance)
        return value
    ranked = sorted(range(len(candidates)), key=lambda i: (score(i), similarities[i], candidates[i]["id"]), reverse=True)
    return [candidates[i] for i in ranked[:limit]], constraints, len(candidates)

def context_for(picks: list[dict], constraints: Constraints) -> list[dict]:
    return [
        dict(id=p["id"], name=p["name"], category=p["category"], price=p["price"],
             description=p["description"][:200],
             variants=[
                 f"{v['size']}/{v['color']} (còn {v['stock']})"
                 for v in p["variants"] if allows_variant(v, constraints)
             ][:6])
        for p in picks
    ]
