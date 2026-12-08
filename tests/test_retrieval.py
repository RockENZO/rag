"""The query engine must hand every fetched restaurant to the LLM.

Needs llama-index-core (Python 3.11+); skipped when it is not installed.
Uses LlamaIndex's mock embedding and LLM, so no API key or network is needed.
"""
import importlib.util
import unittest

HAVE_LLAMA_INDEX = importlib.util.find_spec("llama_index") is not None


@unittest.skipUnless(HAVE_LLAMA_INDEX, "llama-index-core is not installed")
class BuildQueryEngineTests(unittest.TestCase):
    def setUp(self):
        from llama_index.core import PromptTemplate
        from llama_index.core.embeddings import MockEmbedding
        from llama_index.core.llms import MockLLM

        self.embed_model = MockEmbedding(embed_dim=8)
        self.llm = MockLLM()
        self.prompt = PromptTemplate("{context_str}\n{query_str}")

    def test_all_ten_restaurants_reach_the_llm(self):
        from retrieval import build_query_engine, restaurant_documents

        restaurants = [{"name": f"Restaurant {i}", "rating": 4.0 + i / 10} for i in range(10)]
        engine = build_query_engine(
            restaurant_documents(restaurants), self.embed_model, self.llm, self.prompt
        )
        response = engine.query("restaurants near Paris")
        names = sorted(n.node.get_content().split(",")[0] for n in response.source_nodes)
        self.assertEqual(names, sorted(f"Name: Restaurant {i}" for i in range(10)))

    def test_missing_fields_are_shown_as_not_available(self):
        from retrieval import restaurant_documents

        (doc,) = restaurant_documents([{"name": "Cafe"}])
        self.assertEqual(
            doc.text, "Name: Cafe, Rating: N/A, Address: N/A, Price Level: N/A"
        )


if __name__ == "__main__":
    unittest.main()
