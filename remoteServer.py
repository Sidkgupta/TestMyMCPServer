from fastmcp import FastMCP
import random
import json

#fastmcp server instance creation
mcp = FastMCP("Simple Calculation Remote Server")

#Tool1
@mcp.tool
def add(a: int,b: int)-> int:
    """Add two numbers
    Args:
        a: First Number
        b: Second Number
        
    Returns:
    The sum of a and b
    """
    return a+b

#server start remote one
if __name__ == "__main__":
    mcp.run(transport="http", host="127.0.0.1", port=8006)