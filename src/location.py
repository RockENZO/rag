"""Location helpers kept separate from the interactive demo for testability."""

_QUOTES_AND_TRAILING = " \t\"'`.!"
_NO_LOCATION = {"", "none", "n/a", "no location", "unknown"}


def parse_location_reply(reply):
    """Return the location named in the LLM's reply, or ``None`` if there is none.

    The model is asked to answer with just the place or ``none``, but small
    models often add quotes, a full stop or a ``Location:`` label. The
    original casing is kept: ``str.title()`` turned "NYC" into "Nyc" and
    "McLaren Vale" into "Mclaren Vale".
    """
    text = (reply or "").strip()
    # Drop the label before taking the first line, so "Location:\nParis"
    # still yields "Paris" instead of an empty first line.
    if text.lower().startswith("location:"):
        text = text[len("location:"):]
    lines = text.strip().splitlines()
    text = lines[0] if lines else ""
    text = text.strip(_QUOTES_AND_TRAILING)
    if text.lower() in _NO_LOCATION:
        return None
    return text


def geocode_location(gmaps, location):
    """Return ``((lat, lng), None)`` or ``(None, user_message)``.

    Network/API/billing failures are reported differently from an empty
    geocode result so the caller can give an actionable message.
    """
    try:
        results = gmaps.geocode(location)
    except Exception as exc:  # noqa: BLE001 - the demo must keep running
        return None, (
            f"Error geocoding {location}: {exc}. Check network access, billing "
            "and Geocoding API enablement."
        )
    if not results:
        return None, (
            f"Could not find '{location}'. Try a more specific city name, or add the country."
        )
    return results[0]["geometry"]["location"], None
