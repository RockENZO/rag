import os
from llama_index.core import PromptTemplate
from llama_index.embeddings.fastembed import FastEmbedEmbedding
from llama_index.llms.groq import Groq
from googlemaps import Client as GoogleMapsClient

from location import extract_location, geocode_location
from retrieval import build_query_engine, restaurant_documents

# Disable tokenizers parallelism warning
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Set up API keys
groq_api_key = os.getenv('GROQ_API_KEY', '')
google_maps_api_key = os.getenv('GOOGLE_MAPS_API_KEY', '')

if not groq_api_key or not google_maps_api_key:
    print("Please set GROQ_API_KEY and GOOGLE_MAPS_API_KEY environment variables.")
    exit(1)

# Initialize clients
gmaps = GoogleMapsClient(key=google_maps_api_key)
embed_model = FastEmbedEmbedding(model_name="BAAI/bge-small-en-v1.5")
llm = Groq(api_key=groq_api_key, model="llama-3.1-8b-instant")

# Custom prompt for RAG
qa_prompt_tmpl = (
    "Context information is below.\n"
    "---------------------\n"
    "{context_str}\n"
    "---------------------\n"
    "Given the context information and not prior knowledge, "
    "answer the query: {query_str}\n"
    "Provide specific restaurant recommendations with names, ratings, addresses, and brief descriptions.\n"
)
qa_prompt = PromptTemplate(qa_prompt_tmpl)

# Interactive restaurant recommendation RAG
while True:
    try:
        user_query = input("Enter your restaurant query (e.g., 'restaurants near Paris') or 'quit' to exit: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        break
    if user_query.lower() == 'quit':
        break
    if not user_query:
        continue
    
    # Use the LLM to extract the location; an API failure is reported, not raised.
    location_str, message = extract_location(llm, user_query)
    if message:
        print(message)
        continue
    if location_str is None:
        print("Please specify a location in your query, e.g., 'restaurants near Paris'.")
        continue
    
    # Geocode to get lat/lng. The helper separates API failures from an empty
    # result so each gets an actionable message.
    coords, message = geocode_location(gmaps, location_str)
    if message:
        print(message)
        continue

    lat = coords["lat"]
    lng = coords["lng"]
    try:
        # Use Google Maps Places API for nearby restaurants
        places_result = gmaps.places_nearby(location=(lat, lng), radius=5000, type='restaurant')
        restaurants = places_result.get('results', [])[:10]  # Top 10
    except Exception as e:
        print(f"Error fetching restaurants: {e}. Ensure Places API is enabled for your Google Maps key.")
        continue

    if not restaurants:
        print("No restaurants found near that location.")
        continue

    try:
        # Index the fetched restaurants and retrieve all of them as context
        documents = restaurant_documents(restaurants)
        query_engine = build_query_engine(documents, embed_model, llm, qa_prompt)

        # Run the RAG query
        response = query_engine.query(user_query)
        print("Restaurant Recommendations:", response)
    except Exception as e:
        # Groq or embedding failures used to be reported as a Places API problem.
        print(f"Error generating recommendations: {e}. Check GROQ_API_KEY, network access and Groq rate limits.")
