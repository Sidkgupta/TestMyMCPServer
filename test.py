# 1. Global variable declare karein lekin initialize nahi
chatbot_instance = None 

# 2. Ek async function jo chatbot ko initialize karega loop ke andar
async def get_chatbot():
    global chatbot_instance
    if chatbot_instance is None:
        # Connection yahan open hoga loop ke andar
        conn = await aiosqlite.connect(database='ChatBot.db', check_same_thread=False)
        checkpoint = AsyncSqliteSaver(conn=conn)
        
        # Graph compile karte waqt checkpoint pass ho gaya
        chatbot_instance = build_graph(checkpoint)
    return chatbot_instance

# 3. Frontend ke liye modified function
async def fetch_unique_stored_threads():
    # Pehle connection ensure karein
    async with aiosqlite.connect(database='ChatBot.db', check_same_thread=False) as conn:
        temp_checkpoint = AsyncSqliteSaver(conn=conn)
        all_unique_threads = set()
        async for val in temp_checkpoint.list(None):
            all_unique_threads.add(val.config['configurable']['thread_id'])
        return list(all_unique_threads)

# 4. Main execution
async def main():
    # Chatbot ko initialize aur access karein
    chatbot = await get_chatbot()
    
    thread_id = '10' # New thread test
    config = {'configurable': {'thread_id': thread_id}}
    
    input_message = {'messages': [HumanMessage('Apple stock price in INR?')]}
    
    # Ab yeh checkpoint mein auto-save hoga
    response = await chatbot.ainvoke(input_message, config=config)
    print(response["messages"][-1].content)

if __name__ == '__main__':
    asyncio.run(main())