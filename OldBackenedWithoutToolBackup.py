from langgraph.graph import StateGraph,START,END
from typing import TypedDict, Literal, Annotated
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage,HumanMessage,BaseMessage
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages 
import sqlite3
load_dotenv()

import os

os.environ['LANGCHAIN_PROJECT'] = "MyChatBot"

groq_model = ChatGroq(
    model_name="llama-3.1-8b-instant",
    temperature=0
)

class ChatState(TypedDict):
    
    messages: Annotated[list[BaseMessage],add_messages]
    
def ChatMode(state: ChatState):
    messages = state['messages']

    response = groq_model.invoke(messages)
    
    return {'messages':[response]}

## Database setup
conn = sqlite3.connect(database='ChatBot.db',check_same_thread=False)

checkpoint = SqliteSaver(conn=conn)
graph = StateGraph(ChatState)

graph.add_node('ChatMode',ChatMode)

graph.add_edge(START,'ChatMode')
graph.add_edge('ChatMode',END)


chatbot = graph.compile(checkpointer=checkpoint)
"""
thread_id = '2'
chatbot.invoke({'messages':[HumanMessage('I am John Dreck')]},config={'configurable':{'thread_id':thread_id}})
"""
##res = chatbot.get_state(config={'configurable':{'thread_id':thread_id}}).values['messages']

##print(res)
## extract threads to use it on UI
def fetch_unqiue_stored_threads():
    all_unique_threads = set()
    for val in checkpoint.list(None):
        all_unique_threads.add(val.config['configurable']['thread_id'])
        
    return list(all_unique_threads)
