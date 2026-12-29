
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langchain.tools import tool
from utils.web_utils import fetch_web_content
from utils.llm_utils import llm_picker

#------------------------------------ TOOLS ----------------------------------------------#

@tool
def search_tool(query: str) -> str:
    """
    What it does:
    Perform a web search using the provided query and return the results as a string.

    Parameters:
    query (str): The search query string.

    Returns:
    str: The search results are a string.
    """
    result = fetch_web_content(query)
    return result 

# ------------------------------------------- LLM -------------------------------------- #

if __name__ == "__main__":
    query = "Who is Virat Kohli?"
    print(search_tool.invoke(query))
