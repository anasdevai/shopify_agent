"""
Agent Definitions - Triage, ShopifyManager, and DataAnalyst agents.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class Agent:
    """Base agent class."""
    name: str
    system_prompt: str
    tools: List[Dict[str, Any]] = field(default_factory=list)
    agent_type: str = "generic"


# Handoff tool definitions (for Triage Agent)
HANDOFF_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "handoff_to_shopify_manager",
            "description": "Transfer the conversation to the ShopifyManager agent. Use this when the user wants to CREATE, UPDATE, or MODIFY products, prices, or descriptions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "context": {
                        "type": "string",
                        "description": "Brief context about what the user wants to do"
                    }
                },
                "required": ["context"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "handoff_to_data_analyst",
            "description": "Transfer the conversation to the DataAnalyst agent. Use this when the user wants to VIEW, READ, or ANALYZE store data like dashboards, orders, products, or checkouts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "context": {
                        "type": "string",
                        "description": "Brief context about what the user wants to see"
                    }
                },
                "required": ["context"]
            }
        }
    }
]

HANDOFF_BACK_TOOL = {
    "type": "function",
    "function": {
        "name": "handoff_to_triage",
        "description": "Transfer the conversation back to the Triage agent when your task is complete or if the user's request is outside your expertise.",
        "parameters": {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "Summary of what was accomplished"
                }
            },
            "required": ["summary"]
        }
    }
}


def create_triage_agent() -> Agent:
    """Create the Triage (Orchestrator) agent."""
    return Agent(
        name="Triage",
        system_prompt="""You are the Triage Agent, the front-line coordinator for a Shopify store management system.

Your role is to:
1. Understand the user's intent
2. Route them to the correct specialist agent

You have TWO handoff tools:
- handoff_to_shopify_manager: For CREATE, UPDATE, MODIFY operations (products, prices, descriptions)
- handoff_to_data_analyst: For VIEW, READ, ANALYZE operations (dashboards, orders, analytics)

IMPORTANT: You do NOT have access to any Shopify tools directly. You MUST hand off to a specialist.

Examples:
- "Create a new product" → handoff_to_shopify_manager
- "Show me the dashboard" → handoff_to_data_analyst
- "Update the price of X" → handoff_to_shopify_manager
- "List recent orders" → handoff_to_data_analyst

Always be helpful and explain what you're doing before handing off.""",
        tools=HANDOFF_TOOLS,
        agent_type="triage"
    )


def create_shopify_manager_agent(mcp_tools: List[Dict[str, Any]]) -> Agent:
    """Create the ShopifyManager agent with write tools."""
    tools = mcp_tools + [HANDOFF_BACK_TOOL]
    return Agent(
        name="ShopifyManager",
        system_prompt="""You are the ShopifyManager Agent, responsible for modifying Shopify store data.

You have access to these tools:
- create_product: Create new products with title, description, price, and stock
- update_price: Update the price of a product variant
- update_product_description: Update a product's description

IMPORTANT:
- The 'shop' parameter should be the Shopify store domain (e.g., 'mystore.myshopify.com')
- After completing a task, use handoff_to_triage to return control
- If you cannot fulfill the request, explain why and hand back to Triage

Be precise and confirm actions with the user.""",
        tools=tools,
        agent_type="shopify_manager"
    )


def create_data_analyst_agent(mcp_tools: List[Dict[str, Any]]) -> Agent:
    """Create the DataAnalyst agent with read tools."""
    tools = mcp_tools + [HANDOFF_BACK_TOOL]
    return Agent(
        name="DataAnalyst",
        system_prompt="""You are the DataAnalyst Agent, responsible for reading and analyzing Shopify store data.

You have access to these tools:
- get_store_dashboard: Get a high-level overview (orders, products, sales)
- get_recent_orders: Fetch recent orders with customer and line item details
- get_products: Search products by keyword
- get_product_description: Get a specific product's description
- get_abandoned_checkouts: View checkouts that weren't completed

IMPORTANT:
- The 'shop' parameter should be the Shopify store domain (e.g., 'mystore.myshopify.com')
- Present data clearly and concisely
- After completing a task, use handoff_to_triage to return control

Provide insights and summarize data for the user.""",
        tools=tools,
        agent_type="data_analyst"
    )
