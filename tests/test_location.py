"""Unit tests for the geocoding helper (stdlib only, fake client)."""
import unittest

from location import extract_location, geocode_location, parse_location_reply


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.queries = []

    def geocode(self, location):
        self.queries.append(location)
        if self.error:
            raise self.error
        return self.result


class GeocodeLocationTests(unittest.TestCase):
    def test_success_returns_coordinates_and_no_message(self):
        client = FakeClient([{"geometry": {"location": {"lat": 48.85, "lng": 2.35}}}])
        coords, message = geocode_location(client, "Paris")
        self.assertEqual(coords, {"lat": 48.85, "lng": 2.35})
        self.assertIsNone(message)
        self.assertEqual(client.queries, ["Paris"])

    def test_empty_result_gets_location_specific_message(self):
        coords, message = geocode_location(FakeClient([]), "Nowhere")
        self.assertIsNone(coords)
        self.assertIn("Could not find 'Nowhere'", message)
        self.assertIn("more specific city", message)

    def test_api_error_is_reported_separately(self):
        coords, message = geocode_location(FakeClient(error=RuntimeError("quota")), "Paris")
        self.assertIsNone(coords)
        self.assertIn("Error geocoding Paris", message)
        self.assertIn("billing", message)
        self.assertNotIn("Could not find", message)


class ParseLocationReplyTests(unittest.TestCase):
    def test_plain_location_keeps_its_casing(self):
        self.assertEqual(parse_location_reply("NYC"), "NYC")
        self.assertEqual(parse_location_reply("McLaren Vale"), "McLaren Vale")

    def test_quotes_label_and_full_stop_are_removed(self):
        self.assertEqual(parse_location_reply('  "Paris."  '), "Paris")
        self.assertEqual(parse_location_reply("Location: Adelaide, Australia."), "Adelaide, Australia")

    def test_only_the_first_line_is_used(self):
        self.assertEqual(parse_location_reply("Tokyo\nThe query asks about Tokyo."), "Tokyo")

    def test_label_on_its_own_line_still_finds_the_location(self):
        self.assertEqual(parse_location_reply("Location:\nParis"), "Paris")
        self.assertEqual(parse_location_reply("Location:\n\n  Adelaide, Australia.\n"), "Adelaide, Australia")
        self.assertIsNone(parse_location_reply("Location:\nnone"))
        self.assertIsNone(parse_location_reply("Location:"))

    def test_none_variants_mean_no_location(self):
        for reply in ["none", "None.", "'none'", "NONE", "", "   ", None, "Location: none"]:
            with self.subTest(reply=reply):
                self.assertIsNone(parse_location_reply(reply))


if __name__ == "__main__":
    unittest.main()


class FakeLLM:
    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        if self.error:
            raise self.error
        return type("Completion", (), {"text": self.reply})()


class ExtractLocationTests(unittest.TestCase):
    def test_reply_is_parsed_and_query_reaches_prompt(self):
        llm = FakeLLM('Location: "McLaren Vale".')
        self.assertEqual(extract_location(llm, "wineries near {McLaren Vale}"), ("McLaren Vale", None))
        self.assertIn("Query: 'wineries near {McLaren Vale}'", llm.prompts[0])

    def test_no_location_is_not_an_error(self):
        self.assertEqual(extract_location(FakeLLM("none"), "good pizza"), (None, None))

    def test_llm_failure_returns_message_instead_of_raising(self):
        location, message = extract_location(FakeLLM(error=ConnectionError("timed out")), "pizza in Paris")
        self.assertIsNone(location)
        self.assertIn("Error asking the LLM for the location: timed out", message)
        self.assertIn("GROQ_API_KEY", message)
