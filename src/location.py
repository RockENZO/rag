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


LOCATION_PROMPT = (
    "Extract the city or location name from this query. Reply with only the "
    "location name, or 'none' if no location is mentioned. Query: '{query}'"
)


def extract_location(llm, query):
    """Return ``(location, None)``, ``(None, None)`` or ``(None, user_message)``.

    ``(None, None)`` means the model found no location in the query. A failed
    LLM call (network, invalid key, rate limit) returns a message instead of
    raising, so one bad request does not end the interactive session.
    """
    try:
        reply = llm.complete(LOCATION_PROMPT.format(query=query)).text
    except Exception as exc:  # noqa: BLE001 - the demo must keep running
        return None, (
            f"Error asking the LLM for the location: {exc}. Check GROQ_API_KEY, "
            "network access and Groq rate limits."
        )
    return parse_location_reply(reply), None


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
