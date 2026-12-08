"""Build the LlamaIndex query engine over the fetched restaurant records."""
from llama_index.core import Document, VectorStoreIndex


def restaurant_documents(restaurants):
    """One document per Places result, with missing fields shown as N/A."""
    return [
        Document(
            text=(
                f"Name: {r['name']}, Rating: {r.get('rating', 'N/A')}, "
                f"Address: {r.get('vicinity', 'N/A')}, "
                f"Price Level: {r.get('price_level', 'N/A')}"
            )
        )
        for r in restaurants
    ]


def build_query_engine(documents, embed_model, llm, qa_prompt):
    """Return a query engine that passes every fetched restaurant to the LLM.

    LlamaIndex retrieves only 2 nodes by default, so without an explicit
    ``similarity_top_k`` the model saw 2 of the ~10 restaurants fetched.
    """
    index = VectorStoreIndex.from_documents(documents, embed_model=embed_model)
    return index.as_query_engine(
        llm=llm,
        text_qa_template=qa_prompt,
        similarity_top_k=len(documents),
    )
