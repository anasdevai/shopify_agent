"""
MCP Client - Connects to the Shopify MCP server via stdio.
"""
import asyncio
import json
import subprocess
import sys
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional

# Tool categorization for agents
WRITE_TOOLS = ["create_product", "update_price", "update_product_description"]
READ_TOOLS = ["get_store_dashboard", "get_recent_orders", "get_products", "get_product_description", "get_abandoned_checkouts"]


class SimpleMCPClient:
    """
    A simplified MCP client that communicates with the server via subprocess.
    This avoids the complex async context manager issues.
    """
    
    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.tools: List[Dict[str, Any]] = []
        self._request_id = 0
    
    def _get_request_id(self) -> int:
        self._request_id += 1
        return self._request_id
    
    def start(self, cwd: str = "d:/CFO"):
        """Start the MCP server process."""
        try:
            self.process = subprocess.Popen(
                ["uv", "run", "mcp_servers/main.py"],
                cwd=cwd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            # Initialize the connection
            self._send_initialize()
            return True
        except Exception as e:
            print(f"Failed to start MCP server: {e}")
            return False
    
    def stop(self):
        """Stop the MCP server process."""
        if self.process:
            self.process.terminate()
            self.process = None
    
    def _send_request(self, method: str, params: dict = None) -> dict:
        """Send a JSON-RPC request and get response."""
        if not self.process:
            raise RuntimeError("MCP server not started")
        
        request = {
            "jsonrpc": "2.0",
            "id": self._get_request_id(),
            "method": method,
            "params": params or {}
        }
        
        request_str = json.dumps(request) + "\n"
        self.process.stdin.write(request_str)
        self.process.stdin.flush()
        
        # Read response
        response_str = self.process.stdout.readline()
        if response_str:
            return json.loads(response_str)
        return {}
    
    def _send_initialize(self):
        """Send initialize request."""
        return self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "CFO-Agent", "version": "1.0.0"}
        })
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """Get available tools from MCP server."""
        response = self._send_request("tools/list")
        tools = response.get("result", {}).get("tools", [])
        
        openai_tools = []
        for tool in tools:
            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool.get("name", ""),
                    "description": tool.get("description", ""),
                    "parameters": tool.get("inputSchema", {"type": "object", "properties": {}})
                }
            }
            openai_tools.append(openai_tool)
        
        self.tools = openai_tools
        return openai_tools
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Call an MCP tool and return the result."""
        response = self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })
        
        result = response.get("result", {})
        content = result.get("content", [])
        
        if content:
            text_parts = []
            for item in content:
                if isinstance(item, dict) and "text" in item:
                    text_parts.append(item["text"])
            return "\n".join(text_parts) if text_parts else json.dumps(result)
        
        if "error" in response:
            return json.dumps({"error": response["error"]})
        
        return json.dumps({"status": "completed"})


def get_mock_tools() -> List[Dict[str, Any]]:
    """
    Return mock tool definitions when MCP server is unavailable.
    These match the actual MCP server tools.
    """
    return [
        {
            "type": "function",
            "function": {
                "name": "get_store_dashboard",
                "description": "Get a high-level summary of the store including order count, product count, and recent sales.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"}
                    },
                    "required": ["shop"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_recent_orders",
                "description": "Fetches recent orders with line items and customer names.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "limit": {"type": "integer", "description": "Number of orders to fetch", "default": 10},
                        "status": {"type": "string", "description": "Order status filter", "default": "any"}
                    },
                    "required": ["shop"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_products",
                "description": "Search products by keyword. Returns ID, Title, Price, and Inventory.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "search_query": {"type": "string", "description": "Keyword to search for"}
                    },
                    "required": ["shop", "search_query"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_product_description",
                "description": "Get the description of a specific product.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "product_id": {"type": "integer", "description": "The product ID"}
                    },
                    "required": ["shop", "product_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_abandoned_checkouts",
                "description": "Fetch checkouts that were not completed.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"}
                    },
                    "required": ["shop"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_product",
                "description": "Create a new product with a default variant.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "title": {"type": "string", "description": "Product title"},
                        "description": {"type": "string", "description": "Product description"},
                        "price": {"type": "string", "description": "Product price"},
                        "stock": {"type": "integer", "description": "Initial stock quantity"}
                    },
                    "required": ["shop", "title", "description", "price", "stock"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "update_price",
                "description": "Update the price of a specific product variant.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "variant_id": {"type": "integer", "description": "The variant ID"},
                        "new_price": {"type": "string", "description": "The new price"}
                    },
                    "required": ["shop", "variant_id", "new_price"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "update_product_description",
                "description": "Update the description of a specific product.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "shop": {"type": "string", "description": "The Shopify store domain"},
                        "product_id": {"type": "integer", "description": "The product ID"},
                        "description": {"type": "string", "description": "The new description"}
                    },
                    "required": ["shop", "product_id", "description"]
                }
            }
        }
    ]


def filter_tools_for_agent(all_tools: List[Dict[str, Any]], agent_type: str) -> List[Dict[str, Any]]:
    """Filter tools based on agent type."""
    if agent_type == "shopify_manager":
        allowed = WRITE_TOOLS
    elif agent_type == "data_analyst":
        allowed = READ_TOOLS
    else:
        return []
    
    return [t for t in all_tools if t["function"]["name"] in allowed]
