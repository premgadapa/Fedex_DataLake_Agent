
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
load_dotenv()
import os

api_key = os.getenv("MINIMAX_API_KEY")

class llm_picker:
    def __init__(self):
        pass
    
    def agentic_llm(self):
        llm = ChatOpenAI(
            model="MiniMax-M4",
            base_url = "https://api.minimax.io/v1",
            api_key = api_key
            )
        return llm

if __name__ == "__main__":
    obj = llm_picker()
    llm_instance = obj.agentic_llm()
    print(llm_instance.invoke("Hello, How are you ?"))