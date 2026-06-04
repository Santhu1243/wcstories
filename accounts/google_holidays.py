from __future__ import annotations

from calendar import month_name, monthrange
from datetime import date, datetime, timedelta
from threading import Lock
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


GOOGLE_INDIA_HOLIDAY_CALENDAR_ID = "en.indian#holiday@group.v.calendar.google.com"
GOOGLE_INDIA_HOLIDAY_ICS_URL = (
    "https://calendar.google.com/calendar/ical/"
    f"{quote(GOOGLE_INDIA_HOLIDAY_CALENDAR_ID, safe='')}/public/basic.ics"
)
GOOGLE_HOLIDAY_FETCH_TIMEOUT_SECONDS = 20
GOOGLE_HOLIDAY_CACHE_TTL_SECONDS = 60 * 60 * 6

_HOLIDAY_COPY = {
    "diwali": (
        "Festival of Lights",
        "Diwali is a major Hindu festival marked by lamps, family gatherings, and auspicious celebrations across India.",
    ),
    "deepavali": (
        "Festival of Lights",
        "Diwali is a major Hindu festival marked by lamps, family gatherings, and auspicious celebrations across India.",
    ),
    "holi": (
        "Festival of Colors",
        "Holi celebrates the arrival of spring with color, music, and community festivities.",
    ),
    "eid": (
        "Islamic Festival",
        "Eid marks an important Islamic celebration and often affects travel, venue demand, and family schedules.",
    ),
    "ramzan id": (
        "Islamic Festival",
        "Ramzan Id corresponds to Eid al-Fitr and is widely observed across India.",
    ),
    "christmas": (
        "Christian Festival",
        "Christmas is celebrated with church services, family gatherings, and year-end travel across the country.",
    ),
    "navratri": (
        "Festival Season",
        "Navratri is a multi-day festival season that can significantly influence venue availability and family calendars.",
    ),
    "durga puja": (
        "Festival Season",
        "Durga Puja brings major cultural celebrations, especially in eastern India, with heavy travel and vendor demand.",
    ),
    "dussehra": (
        "Festival Day",
        "Dussehra marks the conclusion of Navratri and is widely observed across India.",
    ),
    "ganesh chaturthi": (
        "Festival Day",
        "Ganesh Chaturthi is celebrated with processions, family rituals, and strong local demand in many cities.",
    ),
    "janmashtami": (
        "Festival Day",
        "Janmashtami celebrates the birth of Lord Krishna and is observed with devotional gatherings and fasting.",
    ),
    "raksha bandhan": (
        "Family Festival",
        "Raksha Bandhan is a family-centered festival that can influence travel plans and guest availability.",
    ),
    "maha shivaratri": (
        "Festival Day",
        "Maha Shivaratri is an important Hindu observance and can coincide with temple-centered family events.",
    ),
    "independence day": (
        "National Holiday",
        "Independence Day is a national holiday with broad travel and venue scheduling impact.",
    ),
    "republic day": (
        "National Holiday",
        "Republic Day is a national holiday and can affect logistics, travel, and supplier operations.",
    ),
    "gandhi jayanti": (
        "National Holiday",
        "Gandhi Jayanti is a national holiday observed across India.",
    ),
    "makar sankranti": (
        "Harvest Festival",
        "Makar Sankranti marks a seasonal transition and is observed in many parts of India with regional traditions.",
    ),
    "pongal": (
        "Harvest Festival",
        "Pongal is a major harvest festival in South India and can influence family and vendor schedules.",
    ),
}

_CACHE_LOCK = Lock()
_HOLIDAY_CACHE: dict[str, Any] = {
    "fetched_at": 0.0,
    "events": [],
}


class GoogleHolidayCalendarError(Exception):
    pass


def _unfold_ics_lines(ics_text: str) -> list[str]:
    unfolded_lines: list[str] = []
    for line in ics_text.splitlines():
        if line.startswith((" ", "\t")) and unfolded_lines:
            unfolded_lines[-1] += line[1:]
            continue
        unfolded_lines.append(line)
    return unfolded_lines


def _parse_ics_date(raw_value: str) -> date:
    return datetime.strptime(raw_value[:8], "%Y%m%d").date()


def _normalize_summary(summary: str) -> str:
    return summary.casefold().replace("/", " ").replace("-", " ")


def _build_festival_copy(summary: str, source_type: str) -> tuple[str, str]:
    normalized_summary = _normalize_summary(summary)
    for keyword, copy in _HOLIDAY_COPY.items():
        if keyword in normalized_summary:
            return copy

    if source_type == "Public holiday":
        return (
            "Public Holiday",
            "This public holiday is listed in Google's India public holiday calendar and may affect guest travel and vendor availability.",
        )

    return (
        "Observance",
        "This observance is listed in Google's India public holiday calendar and may be helpful while comparing wedding dates.",
    )


def parse_google_ics_events(ics_text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    current_event: dict[str, str] | None = None

    for line in _unfold_ics_lines(ics_text):
        if line == "BEGIN:VEVENT":
            current_event = {}
            continue

        if line == "END:VEVENT":
            if not current_event:
                continue

            start_value = current_event.get("DTSTART")
            end_value = current_event.get("DTEND")
            summary = current_event.get("SUMMARY")
            if not start_value or not summary:
                current_event = None
                continue

            start_date = _parse_ics_date(start_value)
            end_date = _parse_ics_date(end_value) - timedelta(days=1) if end_value else start_date
            source_type = current_event.get("DESCRIPTION", "").splitlines()[0].strip() or "Holiday"
            category, detail = _build_festival_copy(summary, source_type)

            events.append(
                {
                    "id": current_event.get("UID", f"{summary}-{start_date.isoformat()}"),
                    "title": summary,
                    "start_date": start_date,
                    "end_date": end_date,
                    "source_type": source_type,
                    "category": category,
                    "detail": detail,
                }
            )
            current_event = None
            continue

        if current_event is None or ":" not in line:
            continue

        raw_key, value = line.split(":", 1)
        current_event[raw_key.split(";", 1)[0]] = value.strip()

    events.sort(key=lambda item: (item["start_date"], item["title"]))
    return events


def _download_google_holiday_feed() -> str:
    request = Request(
        GOOGLE_INDIA_HOLIDAY_ICS_URL,
        headers={
            "User-Agent": "WeddingCloud/1.0",
            "Accept": "text/calendar,text/plain;q=0.9,*/*;q=0.1",
        },
    )

    try:
        with urlopen(request, timeout=GOOGLE_HOLIDAY_FETCH_TIMEOUT_SECONDS) as response:
            return response.read().decode("utf-8")
    except (HTTPError, URLError, TimeoutError) as exc:
        raise GoogleHolidayCalendarError("Unable to reach Google holiday calendar.") from exc


def load_google_holiday_events(force_refresh: bool = False) -> list[dict[str, Any]]:
    now = datetime.utcnow().timestamp()

    with _CACHE_LOCK:
        cache_is_fresh = (
            not force_refresh
            and _HOLIDAY_CACHE["events"]
            and (now - _HOLIDAY_CACHE["fetched_at"]) < GOOGLE_HOLIDAY_CACHE_TTL_SECONDS
        )
        if cache_is_fresh:
            return list(_HOLIDAY_CACHE["events"])

    ics_text = _download_google_holiday_feed()
    parsed_events = parse_google_ics_events(ics_text)

    with _CACHE_LOCK:
        _HOLIDAY_CACHE["events"] = parsed_events
        _HOLIDAY_CACHE["fetched_at"] = now

    return list(parsed_events)


def get_google_india_holidays_month(year: int, month: int) -> dict[str, Any]:
    if month < 1 or month > 12:
        raise GoogleHolidayCalendarError("Month must be between 1 and 12.")

    month_start = date(year, month, 1)
    month_end = date(year, month, monthrange(year, month)[1])

    events = load_google_holiday_events()
    matching_events: list[dict[str, Any]] = []

    for event in events:
        if event["end_date"] < month_start or event["start_date"] > month_end:
            continue

        visible_start = max(event["start_date"], month_start)
        visible_end = min(event["end_date"], month_end)
        visible_dates = []
        cursor = visible_start
        while cursor <= visible_end:
            visible_dates.append(cursor.isoformat())
            cursor += timedelta(days=1)

        matching_events.append(
            {
                "id": event["id"],
                "title": event["title"],
                "start_date": event["start_date"].isoformat(),
                "end_date": event["end_date"].isoformat(),
                "dates_in_month": visible_dates,
                "display_date": event["start_date"].strftime("%d %b %Y"),
                "display_range": (
                    event["start_date"].strftime("%d %b %Y")
                    if event["start_date"] == event["end_date"]
                    else f"{event['start_date'].strftime('%d %b %Y')} - {event['end_date'].strftime('%d %b %Y')}"
                ),
                "source_type": event["source_type"],
                "category": event["category"],
                "detail": event["detail"],
            }
        )

    return {
        "year": year,
        "month": month,
        "month_label": f"{month_name[month]} {year}",
        "festivals": matching_events,
        "source": {
            "name": "Google Calendar - Holidays in India",
            "url": GOOGLE_INDIA_HOLIDAY_ICS_URL,
        },
    }
