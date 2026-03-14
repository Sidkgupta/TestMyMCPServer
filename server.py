import random
from fastmcp import FastMCP

# our mcpserver instance
mcp = FastMCP(name="LocalChatBotServer")

@mcp.tool
def addnum(firstnumber: int,secondnumber: int)-> int:
    "Add two numbers and return its sum"
    return firstnumber+secondnumber

if __name__ == "__main__":
    mcp.run()
    
