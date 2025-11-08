"""Разбор карточки объявления из выдачи Циан. В сеть не ходит, поэтому легко тестируется."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from bs4 import BeautifulSoup, Tag

AO_CODES = {"ЦАО", "САО", "СВАО", "ВАО", "ЮВАО", "ЮАО", "ЮЗАО", "ЗАО", "СЗАО", "ЗелАО", "НАО", "ТАО"}
STREET_WORDS = ("улица", "проспект", "шоссе", "бульвар", "переулок", "набережная", "площадь", "аллея",
                "микрорайон", "проезд", "тракт", "тупик", "квартал")


@dataclass
class Listing:
    id: int
    url: str
    title: str
    price: int
    rooms: int | None = None
    total_area: float | None = None
    floor: int | None = None
    floors: int | None = None
    address: str | None = None
    ao: str | None = None
    district: str | None = None
    street: str | None = None
    house: str | None = None
    metro: str | None = None
    metro_minutes: int | None = None
    metro_mode: str | None = None
    commission: str | None = None
    deposit_amount: int | None = None
    counters_included: bool | None = None
    property_type: str | None = None
    description: str | None = None
    photo_count: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def parse_price(text: str) -> int | None:
    digits = re.sub(r"\D", "", text or "")
    return int(digits) if digits else None


def parse_area(text: str) -> float | None:
    # Бывает и 56,4 м², и 3 300 м² с пробелом внутри числа
    m = re.search(r"(\d[\d\s]*[.,]?\d*)\s*м²", text or "")
    return float(m.group(1).replace(" ", "").replace(" ", "").replace(",", ".")) if m else None


def parse_rooms(text: str) -> int | None:
    t = (text or "").lower()
    if "студия" in t:
        return 0
    m = re.search(r"(\d+)-комн", t)
    return int(m.group(1)) if m else None


def parse_floors(text: str) -> tuple[int | None, int | None]:
    m = re.search(r"(\d+)\s*/\s*(\d+)\s*этаж", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def parse_property_type(text: str) -> str:
    t = (text or "").lower()
    if "апартамент" in t:
        return "апартаменты"
    if "комната" in t:
        return "комната"
    if "студия" in t:
        return "студия"
    return "квартира"


def parse_address(labels: list[str]) -> dict[str, str | None]:
    """Раскладывает метки адреса на округ, район, улицу и дом."""
    out: dict[str, str | None] = {"ao": None, "district": None, "street": None, "house": None}
    for raw in labels:
        text = raw.strip()
        if not text or text == "Москва" or text.startswith("м."):
            continue
        code = re.sub(r"\s*\(.*\)", "", text)
        if code in AO_CODES:
            out["ao"] = code
        elif "р-н" in text:
            out["district"] = text.replace("р-н", "").strip()
        elif text[0].isdigit():
            out["house"] = text
        elif any(w in text.lower() for w in STREET_WORDS):
            out["street"] = text
    return out


def parse_metro(text: str) -> tuple[int | None, str | None]:
    t = (text or "").lower()
    m = re.search(r"(\d+)", t)
    mode = "walk" if "пешком" in t else "transport" if "транспорт" in t else None
    return (int(m.group(1)) if m else None), mode


def parse_terms(text: str) -> dict:
    t = (text or "").lower()
    deposit = re.search(r"залог\s*([\d\s ]+)", t)
    return {
        "commission": text or None,
        "deposit_amount": parse_price(deposit.group(1)) if deposit else None,
        "counters_included": None if not t else ("без счётчиков" not in t and "без счетчиков" not in t),
    }


def _text(card: Tag, **attrs) -> str:
    el = card.find(attrs=attrs)
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)) if el else ""


def parse_card(card: Tag) -> Listing | None:
    link = card.find("a", href=lambda h: h and "/rent/flat/" in h)
    if not link:
        return None
    url = link["href"] if link["href"].startswith("http") else "https://www.cian.ru" + link["href"]
    id_match = re.search(r"/rent/flat/(\d+)", url)
    price = parse_price(_text(card, **{"data-mark": "MainPrice"}))
    if not id_match or not price:
        return None
    title = _text(card, **{"data-mark": "OfferTitle"})
    subtitle = _text(card, **{"data-mark": "OfferSubtitle"})
    spec = subtitle or title
    floor, floors = parse_floors(spec)
    labels = [el.get_text(strip=True) for el in card.find_all(attrs={"data-name": "GeoLabel"})]
    address_parts = [x for x in labels if x and x != "Москва" and not x.startswith("м.")]
    metro, minutes, mode = None, None, None
    geo = card.find(attrs={"data-name": "SpecialGeo"})
    if geo:
        a = geo.find("a")
        metro = a.get_text(strip=True) if a else None
        remote = geo.find(class_=lambda c: c and "remoteness" in c)
        minutes, mode = parse_metro(remote.get_text(" ", strip=True) if remote else "")
    photos = card.find_all("img", src=lambda s: s and "cdn-cian" in s)
    return Listing(
        id=int(id_match.group(1)),
        url=url,
        title=title,
        price=price,
        rooms=parse_rooms(spec),
        total_area=parse_area(spec),
        floor=floor,
        floors=floors,
        address=", ".join(address_parts) or None,
        metro=metro,
        metro_minutes=minutes,
        metro_mode=mode,
        property_type=parse_property_type(spec),
        description=_text(card, **{"data-name": "Description"}) or None,
        photo_count=len(photos) or None,
        **parse_address(labels),
        **parse_terms(_text(card, **{"data-mark": "PriceInfo"})),
    )


def parse_page(html: str) -> list[Listing]:
    soup = BeautifulSoup(html, "lxml")
    cards = soup.find_all("article", attrs={"data-name": "CardComponent"})
    return [x for x in (parse_card(c) for c in cards) if x is not None]
