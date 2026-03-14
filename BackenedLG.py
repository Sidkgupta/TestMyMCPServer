from langgraph.graph import StateGraph,START,END
from typing import TypedDict, Literal, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage,HumanMessage,BaseMessage
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages 
import sqlite3
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_tavily import TavilySearch
from langchain_core. tools import tool
import requests
import random
import time
load_dotenv()
import os

os.environ['LANGCHAIN_PROJECT'] = "MyChatBotWithTools"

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
    
def chat_node(state: ChatState):
    """LLM Node that may asnwer or call a tool"""
    messages = state["messages"]
    full_messages = [system_instruction] + messages
    llm_response = model_with_tools.invoke(full_messages)
    
    return  {"messages":[llm_response]}

## Database setup
conn = sqlite3.connect(database='ChatBot.db',check_same_thread=False)

checkpoint = SqliteSaver(conn=conn)
graph = StateGraph(ChatState)

tool_node = ToolNode(tools)
# define graph 
graph = StateGraph(ChatState)
graph.add_node("chat_node",chat_node)
graph.add_node("tools",tool_node)
# defining edges
graph.add_edge(START,"chat_node")
graph.add_conditional_edges("chat_node",tools_condition)
graph.add_edge("tools","chat_node")
# define graph 
graph1 = StateGraph(ChatState)
graph1.add_node("chat_node",chat_node)
graph1.add_node("tools",tool_node)
# defining edges
graph1.add_edge(START,"chat_node")
graph1.add_conditional_edges("chat_node",tools_condition)
graph1.add_edge("tools","chat_node")


chatbot = graph1.compile(checkpointer=checkpoint)

##thread_id = '9'
##response = chatbot.invoke({'messages':[HumanMessage('What is best two jobs in delhi for senior devops engineer')]},config={'configurable':{'thread_id':thread_id}})
##print(response["messages"][-1].content)
##res = chatbot.get_state(config={'configurable':{'thread_id':thread_id}}).values['messages']
##print(res)


## extract threads to use it on UI
def fetch_unqiue_stored_threads():
    all_unique_threads = set()
    for val in checkpoint.list(None):
        all_unique_threads.add(val.config['configurable']['thread_id'])
        
    return list(all_unique_threads)
