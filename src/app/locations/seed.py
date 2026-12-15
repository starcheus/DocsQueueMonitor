"""Seed data for MVP locations.

Sources verified from official center pages on *.pasport.org.ua
(e.g. https://prague.pasport.org.ua/solutions/e-queue,
https://valencia.pasport.org.ua/solutions/e-queue).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Country, Location
from app.domain.enums import CheckerType, LocationStatus
from app.locations.markers import DEFAULT_PASPORT_MARKERS

# MVP hubs: Prague, Warsaw, Berlin, Kraków, Gdańsk, Valencia, Bratislava.
MVP_COUNTRIES: list[dict[str, Any]] = [
    {"code": "CZ", "name": "Чехія", "sort_order": 10},
    {"code": "PL", "name": "Польща", "sort_order": 20},
    {"code": "DE", "name": "Німеччина", "sort_order": 30},
    {"code": "ES", "name": "Іспанія", "sort_order": 40},
    {"code": "SK", "name": "Словаччина", "sort_order": 50},
    {"code": "IT", "name": "Італія", "sort_order": 60},
    {"code": "BG", "name": "Болгарія", "sort_order": 70},
    {"code": "MD", "name": "Молдова", "sort_order": 80},
    {"code": "CA", "name": "Канада", "sort_order": 90},
    {"code": "GB", "name": "Велика Британія", "sort_order": 100},
    {"code": "BE", "name": "Бельгія", "sort_order": 110},
    {"code": "SI", "name": "Словенія", "sort_order": 120},
]

MVP_LOCATIONS: list[dict[str, Any]] = [
    {
        "country_code": "CZ",
        "slug": "prague",
        "city": "Prague",
        "display_name": "Прага",
        "timezone": "Europe/Prague",
        "official_url": "https://prague.pasport.org.ua/",
        "queue_url": "https://prague.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "PL",
        "slug": "warsaw",
        "city": "Warsaw",
        "display_name": "Варшава",
        "timezone": "Europe/Warsaw",
        "official_url": "https://warszawa.pasport.org.ua/",
        "queue_url": "https://warszawa.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "DE",
        "slug": "berlin",
        "city": "Berlin",
        "display_name": "Берлін",
        "timezone": "Europe/Berlin",
        "official_url": "https://berlin.pasport.org.ua/",
        "queue_url": "https://berlin.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "PL",
        "slug": "krakow",
        "city": "Kraków",
        "display_name": "Краків",
        "timezone": "Europe/Warsaw",
        "official_url": "https://krakow.pasport.org.ua/",
        "queue_url": "https://krakow.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "PL",
        "slug": "gdansk",
        "city": "Gdańsk",
        "display_name": "Гданськ",
        "timezone": "Europe/Warsaw",
        "official_url": "https://gdansk.pasport.org.ua/",
        "queue_url": "https://gdansk.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "ES",
        "slug": "valencia",
        "city": "Valencia",
        "display_name": "Валенсія",
        "timezone": "Europe/Madrid",
        "official_url": "https://valencia.pasport.org.ua/",
        "queue_url": "https://valencia.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "SK",
        "slug": "bratislava",
        "city": "Bratislava",
        "display_name": "Братислава",
        "timezone": "Europe/Bratislava",
        "official_url": "https://bratislava.pasport.org.ua/",
        "queue_url": "https://bratislava.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "PL",
        "slug": "wroclaw",
        "city": "Wrocław",
        "display_name": "Вроцлав",
        "timezone": "Europe/Warsaw",
        "official_url": "https://wroclaw.pasport.org.ua/",
        "queue_url": "https://wroclaw.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "DE",
        "slug": "cologne",
        "city": "Cologne",
        "display_name": "Кельн",
        "timezone": "Europe/Berlin",
        "official_url": "https://cologne.pasport.org.ua/",
        "queue_url": "https://cologne.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "DE",
        "slug": "munich",
        "city": "Munich",
        "display_name": "Мюнхен",
        "timezone": "Europe/Berlin",
        "official_url": "https://munich.pasport.org.ua/",
        "queue_url": "https://munich.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "ES",
        "slug": "madrid",
        "city": "Madrid",
        "display_name": "Мадрид",
        "timezone": "Europe/Madrid",
        "official_url": "https://madrid.pasport.org.ua/",
        "queue_url": "https://madrid.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "ES",
        "slug": "barcelona",
        "city": "Barcelona",
        "display_name": "Барселона",
        "timezone": "Europe/Madrid",
        "official_url": "https://barcelona.pasport.org.ua/",
        "queue_url": "https://barcelona.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "IT",
        "slug": "milan",
        "city": "Milan",
        "display_name": "Мілан",
        "timezone": "Europe/Rome",
        "official_url": "https://milan.pasport.org.ua/",
        "queue_url": "https://milan.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "BG",
        "slug": "varna",
        "city": "Varna",
        "display_name": "Варна",
        "timezone": "Europe/Sofia",
        "official_url": "https://varna.pasport.org.ua/",
        "queue_url": "https://varna.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "MD",
        "slug": "chisinau",
        "city": "Chișinău",
        "display_name": "Кишинів",
        "timezone": "Europe/Chisinau",
        "official_url": "https://chisinau.pasport.org.ua/",
        "queue_url": "https://chisinau.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "CA",
        "slug": "toronto",
        "city": "Toronto",
        "display_name": "Торонто",
        "timezone": "America/Toronto",
        "official_url": "https://toronto.pasport.org.ua/",
        "queue_url": "https://toronto.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "CA",
        "slug": "burlington",
        "city": "Burlington",
        "display_name": "Берлінгтон",
        "timezone": "America/Toronto",
        "official_url": "https://burlington.pasport.org.ua/",
        "queue_url": "https://burlington.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "GB",
        "slug": "london",
        "city": "London",
        "display_name": "Лондон",
        "timezone": "Europe/London",
        "official_url": "https://london.pasport.org.ua/",
        "queue_url": "https://london.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "BE",
        "slug": "kortrijk",
        "city": "Kortrijk",
        "display_name": "Кортрейк",
        "timezone": "Europe/Brussels",
        "official_url": "https://kortrijk.pasport.org.ua/",
        "queue_url": "https://kortrijk.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
    {
        "country_code": "SI",
        "slug": "ljubljana",
        "city": "Ljubljana",
        "display_name": "Любляна",
        "timezone": "Europe/Ljubljana",
        "official_url": "https://ljubljana.pasport.org.ua/",
        "queue_url": "https://ljubljana.pasport.org.ua/solutions/e-queue",
        "is_active": True,
        "checker_type": CheckerType.BROWSER.value,
    },
]


async def seed_countries_and_locations(session: AsyncSession) -> dict[str, int]:
    """Idempotently insert MVP countries and locations.

    Returns counts: {"countries_created": N, "locations_created": M}.
    """
    countries_created = 0
    locations_created = 0

    code_to_country: dict[str, Country] = {}
    for payload in MVP_COUNTRIES:
        existing = await session.scalar(
            select(Country).where(Country.code == payload["code"]),
        )
        if existing is None:
            country = Country(
                code=payload["code"],
                name=payload["name"],
                is_active=True,
                sort_order=payload["sort_order"],
            )
            session.add(country)
            await session.flush()
            countries_created += 1
            code_to_country[payload["code"]] = country
        else:
            existing.name = payload["name"]
            existing.sort_order = payload["sort_order"]
            existing.is_active = True
            code_to_country[payload["code"]] = existing

    locations_updated = 0
    for payload in MVP_LOCATIONS:
        existing = await session.scalar(
            select(Location).where(Location.slug == payload["slug"]),
        )
        if existing is not None:
            # Keep URLs/active flags in sync and refresh marker config used by checkers.
            existing.city = payload["city"]
            existing.display_name = payload["display_name"]
            existing.timezone = payload["timezone"]
            existing.official_url = payload["official_url"]
            existing.queue_url = payload["queue_url"]
            existing.checker_type = payload["checker_type"]
            existing.checker_config = dict(DEFAULT_PASPORT_MARKERS)
            existing.is_active = payload["is_active"]
            locations_updated += 1
            continue
        country = code_to_country[payload["country_code"]]
        location = Location(
            country_id=country.id,
            slug=payload["slug"],
            city=payload["city"],
            display_name=payload["display_name"],
            timezone=payload["timezone"],
            official_url=payload["official_url"],
            queue_url=payload["queue_url"],
            checker_type=payload["checker_type"],
            checker_config=dict(DEFAULT_PASPORT_MARKERS),
            is_active=payload["is_active"],
            current_status=LocationStatus.UNKNOWN.value,
            previous_status=LocationStatus.UNKNOWN.value,
        )
        session.add(location)
        locations_created += 1

    await session.flush()
    return {
        "countries_created": countries_created,
        "locations_created": locations_created,
        "locations_updated": locations_updated,
    }
