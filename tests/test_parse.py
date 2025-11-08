"""Карточка собрана вручную по разметке выдачи."""

from bs4 import BeautifulSoup

from rent.scraping import parse

CARD = """
<article data-name="CardComponent">
  <a href="https://www.cian.ru/rent/flat/322790784/">ссылка</a>
  <span data-mark="OfferTitle">Уютная квартира у метро</span>
  <span data-mark="OfferSubtitle">2-комн. квартира, 87,5 м², 15/30 этаж</span>
  <span data-mark="MainPrice"><span>130 000 ₽/мес.</span></span>
  <p data-mark="PriceInfo">От года, комм. платежи включены (без счётчиков), комиссия 50%, залог 130 000 ₽</p>
  <div data-name="SpecialGeo"><a>Тимирязевская</a><div class="_93444fe79c--remoteness--q8IXp">1 минута пешком</div></div>
  <a data-name="GeoLabel">Москва</a><a data-name="GeoLabel">САО</a><a data-name="GeoLabel">р-н Тимирязевский</a>
  <a data-name="GeoLabel">м. Тимирязевская</a><a data-name="GeoLabel">Дмитровское шоссе</a><a data-name="GeoLabel">13А</a>
  <div data-name="Description"><p>Строго без животных.</p></div>
  <img src="https://images.cdn-cian.ru/1.jpg"><img src="https://images.cdn-cian.ru/2.jpg">
</article>
"""


def test_parse_card_extracts_all_fields():
    listing = parse.parse_card(BeautifulSoup(CARD, "lxml").find("article"))
    assert listing.id == 322790784
    assert listing.price == 130_000
    assert (listing.rooms, listing.total_area, listing.floor, listing.floors) == (2, 87.5, 15, 30)
    assert listing.address == "САО, р-н Тимирязевский, Дмитровское шоссе, 13А"
    assert (listing.ao, listing.district, listing.street, listing.house) == ("САО", "Тимирязевский", "Дмитровское шоссе", "13А")
    assert (listing.metro, listing.metro_minutes, listing.metro_mode) == ("Тимирязевская", 1, "walk")
    assert listing.deposit_amount == 130_000
    assert listing.counters_included is False
    assert listing.photo_count == 2


def test_parse_page_skips_cards_without_price():
    broken = CARD.replace('data-mark="MainPrice"', 'data-mark="Other"')
    assert len(parse.parse_page(CARD + broken)) == 1


def test_area_with_thousands_separator():
    assert parse.parse_area("2-комн. квартира, 3 300 м², 3/17 этаж") == 3300.0
    assert parse.parse_area("Студия, 18,4 м²") == 18.4


def test_new_moscow_ao_label():
    parts = parse.parse_address(["Москва", "НАО (Новомосковский)", "улица Саларьевская", "10к2"])
    assert parts["ao"] == "НАО"


def test_rooms_and_type():
    assert parse.parse_rooms("Студия, 25 м²") == 0
    assert parse.parse_property_type("2-комн. апартаменты, 83 м²") == "апартаменты"
