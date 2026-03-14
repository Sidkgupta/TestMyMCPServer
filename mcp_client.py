from langgraph.graph import StateGraph,START,END
from typing import TypedDict, Literal, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage,HumanMessage,BaseMessage
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph.message import add_messages 
import aiosqlite
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_tavily import TavilySearch
from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient
import asyncio
import requests
import random
import time

load_dotenv()

import os

##os.environ['LANGCHAIN_PROJECT'] = "MyChatBotWithTools"

#MCP client for local FastMCP server
client = MultiServerMCPClient(
    {

"arith": {
"transport": "stdio",
"command": "python3",
"args": ["/Users/nitish/Desktop/mcp-math-server/main.py"],
}
    }
)

model = ChatGroq(
    ##model_name="llama-3.1-8b-instant",
    model_name="meta-llama/llama-4-scout-17b-16e-instruct",
    
    temperature=0
)
system_instruction = SystemMessage(
    content="""Strictly avoid using LaTeX or math mode ($) for normal text. 
    Write responses in plain, clear text. Only use LaTeX for actual complex 
    mathematical formulas if requested."""
)

#*********New Tool level Code

search_tool = TavilySearch(
    max_results=2
)

#our custom tool
@tool
def calculator(num1: float,num2: float,operation: str)-> dict:
    """
    Peform basic arithmetic operation on two numbers.
    Supported Operations are: addition or add, subtract or subtraction, multiply, division
    Rule:Do not assume any context from previous mathematical operations unless explicitly mentioned in the latest user query.
    """
    try:
        if operation == "add":
            result = num1 + num2
        elif operation == "sub":
            result = num1 - num2
        elif operation == "multiply":
            result = num1 * num2
        elif operation == "division":
            if num2 == 0:
               return {"error":"Divsion by zero is not allowed"}
            result = num1 / num2
        else:
                return {"error":f"Unsupported Operation '{operation}'"}  
        return {"num1": num1,"num2":num2,"operation":operation,"result":result}  
          
    except Exception as e:
         return {"error":str(e)}
        
            
@tool
def fetch_stock_price(symbol: str)-> dict:
    """  
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA')
    using Alpha Vantage with API key in the URL.
    
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=53DEW3W9HDBZJXF4"
     
    response = requests.get(url)
    return response.json()

# tools list
tools = [fetch_stock_price,search_tool,calculator]

#attach with our model
model_with_tools = model.bind_tools(tools)


#*********ended here tool level code
# define state
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage],add_messages]

chatbot_instance = None 


async def get_chatbot():
    global chatbot_instance
    if chatbot_instance is None:
        
        conn = await aiosqlite.connect(database='ChatBot.db', check_same_thread=False)
        checkpoint = AsyncSqliteSaver(conn=conn)
    
        chatbot_instance = build_graph(checkpoint)
    return chatbot_instance


def build_graph(checkpoint):
    
    async def chat_node(state: ChatState):
        """LLM Node that may asnwer or call a tool"""
        messages = state["messages"]
        full_messages = [system_instruction] + messages
        llm_response = await model_with_tools.ainvoke(full_messages)
    
        return  {"messages":[llm_response]}

    
    tool_node = ToolNode(tools)
    
    # define graph 
    graph = StateGraph(ChatState)
    graph.add_node("chat_node",chat_node)
    graph.add_node("tools",tool_node)
    # defining edges
    graph.add_edge(START,"chat_node")
    graph.add_conditional_edges("chat_node",tools_condition)
    graph.add_edge("tools","chat_node")
    
    chatbot = graph.compile(checkpointer=checkpoint)
    
    return chatbot


async def main():
    
    chatbot = await get_chatbot()
    thread_id = '9'
    response = await chatbot.ainvoke({'messages':[HumanMessage('What is the best place in delhi to visit in each season?')]},config={'configurable':{'thread_id':thread_id}})
    print(response["messages"][-1].content)

if __name__ == '__main__':
    
    asyncio.run(main())


##extract threads to use it on UI
async def fetch_unique_stored_threads():
    async with aiosqlite.connect(database='ChatBot.db', check_same_thread=False) as conn:
        temp_checkpoint = AsyncSqliteSaver(conn=conn)
    all_unique_threads = set()
    async for val in temp_checkpoint.list(None):
        all_unique_threads.add(val.config['configurable']['thread_id'])
        
    return list(all_unique_threads)
