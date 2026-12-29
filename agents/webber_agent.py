
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langchain.tools import tool
from utils.web_utils import fetch_web_content
from utils.llm_utils import llm_picker 
from models.agent_schemas import WebberAgent_Schema
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, START, END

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

Tools_List = [search_tool]
# ------------------------------------------- LLM -------------------------------------- #

llm_picker_obj = llm_picker()
llm_obj = llm_picker_obj.agentic_llm()
llm_bind = llm_obj.bind_tools(Tools_List)


#------------------------------------ Agent ----------------------------------------------#

def llm_node(state: WebberAgent_Schema) -> WebberAgent_Schema:

    messages_input = state.messages # Because It's a Pydantic Model
    response = llm_bind.invoke(f"Answer the following question based on the conversation: {str(messages_input)}")

    state.messages = messages_input + [response]

    return state

def tool_node(state: WebberAgent_Schema) -> WebberAgent_Schema:

    messages_input = state.messages # Because It's aPydantic Model

    tools_results = []
    tools_by_name = {tool.name: tool for tool in Tools_List}

    tool_calls = state.messages[-1].tool_calls

    for tool_call in tool_calls:
        tool = tools_by_name[tool_call['name']]
        observation = tool.invoke(tool_call['args'])
        tools_results = tools_results + [ToolMessage(content=observation, tool_call_id=tool_call['id'])]
    
    state.messages = messages_input + tools_results

    return state

webber_agent_graph = StateGraph(WebberAgent_Schema)
webber_agent_graph.add_node("llm_node", llm_node)
webber_agent_graph.add_node("tool_node", tool_node)

webber_agent_graph.add_edge(START, "llm_node")

# Function for conditional edge
def is_tool_call(state: WebberAgent_Schema) -> bool:
    
    tool_calls = state.messages[-1].tool_calls

    if tool_calls :
        return "tool_node"
    else:
        return "end"

webber_agent_graph.add_conditional_edges(
    "llm_node", is_tool_call,
    {
        "tool_node": "tool_node",
        "end": END
    }
)

webber_agent_graph.add_edge("tool_node", "llm_node")

webber_agent = webber_agent_graph.compile()


#------------------------------------ Main ----------------------------------------------#
if __name__ == "__main__":

    from IPython.display import display, Image
    img = Image(webber_agent.get_graph().draw_mermaid_png())

    with open("webber_agent_graph.png", "wb") as f:
        f.write(img.data)

    query = "What's the latest news on NVIDIA"

    response = webber_agent.invoke(
        {"messages": [HumanMessage(content=query)]}
    )

    print(response)
   