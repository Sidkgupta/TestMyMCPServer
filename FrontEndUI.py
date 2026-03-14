import streamlit as st 
from langchain_core.messages import HumanMessage,AIMessage
from BackenedLG import chatbot, fetch_unique_stored_threads
import uuid
import asyncio

def generate_thread_id():
    return str(uuid.uuid4()) 

def reset_chat():
    st.session_state['thread_id'] = generate_thread_id()
    st.session_state['messages_history'] = []

def add_thread(thread_id, first_message):
    #  ID exist in list of dict 
    exists = any(thread['id'] == thread_id for thread in st.session_state['chat_threads'])
    
    if not exists:
       
        title = first_message[:25] + "..." if len(first_message) > 25 else first_message
        st.session_state['chat_threads'].insert(0,{
            'id': thread_id,
            'title': title
        })
        
def load_message_history_byID(thread_id):
   
    return chatbot.get_state(config={'configurable':{'thread_id':thread_id}}).values['messages']

# *******************************functions ended

# **********Session code started
if 'messages_history' not in st.session_state:
    st.session_state['messages_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    unique_ids = asyncio.run(fetch_unique_stored_threads())
    formatted_threads = []

    for tid in unique_ids:
        try:
            
            state = chatbot.get_state(config={'configurable': {'thread_id': tid}})
        
            if state.values and 'messages' in state.values and len(state.values['messages']) > 0:
                first_msg = state.values['messages'][0].content
                title = first_msg[:25] + "..." if len(first_msg) > 25 else first_msg
            else:
                title = f"Empty Chat ({tid[:5]})"
        except Exception:
            title = f"Chat {tid[:5]}"

        formatted_threads.append({
            'id': tid,
            'title': title
        })
    
    st.session_state['chat_threads'] = formatted_threads
# **********Session code ended

# ********************sidebar start
st.sidebar.title("ChatBot With Resume Chat feature")

if st.sidebar.button('New Chat'):
    reset_chat()
    st.rerun() 

st.sidebar.header('My Conversations')

# Loop through dictionaries to show titles
for thread in st.session_state['chat_threads']:
    
    if st.sidebar.button(label=thread['title'], key=thread['id']):
        st.session_state['thread_id'] = thread['id']
        
        messages = load_message_history_byID(thread['id'])
        
        temp_messages = []
        for msg in messages:
            role = 'user' if isinstance(msg, HumanMessage) else 'AI Assistant'
            temp_messages.append({'role': role, 'content': msg.content})
        
        st.session_state['messages_history'] = temp_messages
        st.rerun()

# ********************sidebar end

# Display Chat History
for msg in st.session_state['messages_history']:
    with st.chat_message(msg['role']):
        st.write(msg['content'])

user_input = st.chat_input('Start Typing....')

if user_input:
    
    is_new_thread = not any(thread['id'] == st.session_state['thread_id'] for thread in st.session_state['chat_threads'])
    add_thread(st.session_state['thread_id'], user_input)
   
    st.session_state['messages_history'].append({'role':'user','content':user_input})
    with st.chat_message('user'):
        st.write(user_input)
        
    ## this one was without thread grouping
    ##CONFIG = {'configurable':{'thread_id':st.session_state['thread_id']}}
    
    ## new way to add to start thread grouping
    CONFIG = {
        'configurable':{'thread_id':st.session_state['thread_id']},
        'metadata':{'thread_id':st.session_state['thread_id']},
        'run_name':'Chat_Conversation' ## this is to update run-name
              }
  
        ## with tool name as well->
    with st.chat_message('AI Assistant'):
        tool_box = st.empty()
        response_box = st.empty()
    
        full_response = ""

        for msgchunk, metadata in chatbot.stream(
            {'messages': [HumanMessage(user_input)]}, config=CONFIG,
           stream_mode='messages'
           ):
             node = metadata.get("langgraph_node", "")

             # 🔧 Tool being called
             if hasattr(msgchunk, 'tool_calls') and msgchunk.tool_calls:
               for tc in msgchunk.tool_calls:
                  if tc.get('name'):
                    tool_box.info(f"🔧 Calling tool: `{tc['name']}`...")

              # ✅ Tool finished
             if hasattr(msgchunk, 'name') and msgchunk.name and node == 'tools':
               tool_box.success(f"✅ `{msgchunk.name}` done")

            # 💬 Stream AI text only — safely extract string content
             if isinstance(msgchunk, AIMessage):
             # ✅ content can be str or list — handle both
                if isinstance(msgchunk.content, str) and msgchunk.content:
                  full_response += msgchunk.content
                  response_box.markdown(full_response + "▌")
                elif isinstance(msgchunk.content, list):
                   for block in msgchunk.content:
                     if isinstance(block, dict) and block.get("type") == "text":
                        full_response += block["text"]
                        response_box.markdown(full_response + "▌")

        response_box.markdown(full_response)  # remove cursor at end
        ##tool_box.empty()  # ✅ clears the green tool box after response is ready
    
    st.session_state['messages_history'].append({'role':'AI Assistant','content':full_response})
    if is_new_thread:
        st.rerun()