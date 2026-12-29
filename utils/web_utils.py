
from tavily import TavilyClient
import os
from dotenv import load_dotenv
load_dotenv()

tavily_api_key = os.getenv("TAVILY_API_KEY")

def fetch_web_content(query:str) -> str:

    tavily_client = TavilyClient(api_key=tavily_api_key)
    response = tavily_client.search(query)
    return str(response['results'])

if __name__ == "__main__":
    query = "Who is Virat Kohli"
    content = fetch_web_content(query)
    print(content)