"""
Orchestrator - Main conversation loop with agent handoff logic.
Simplified version that works with Streamlit's event loop.
"""
import json
from typing import Dict, Any, Optional, List

from .config import client, MODEL_NAME
from .agents import Agent, create_triage_agent, create_shopify_manager_agent, create_data_analyst_agent
from .mcp_client import SimpleMCPClient, filter_tools_for_agent, WRITE_TOOLS, READ_TOOLS


class Orchestrator:
    """Manages agent handoffs and conversation flow."""
    
    def __init__(self, shop_domain: str):
        self.shop_domain = shop_domain
        self.all_mcp_tools: List[Dict[str, Any]] = []
        self.agents: Dict[str, Agent] = {}
        self.current_agent: Optional[Agent] = None
        self.conversation_history: List[Dict[str, str]] = []
        self.tool_call_log: List[str] = []
        self.mcp_client = SimpleMCPClient()
    
    def initialize(self):
        """Initialize agents with tools."""
        # Start MCP server
        if self.mcp_client.start():
            self.all_mcp_tools = self.mcp_client.list_tools()
        else:
            return "Failed to start MCP server. Check logs."
        
        # Create agents
        self.agents["triage"] = create_triage_agent()
        self.agents["shopify_manager"] = create_shopify_manager_agent(
            filter_tools_for_agent(self.all_mcp_tools, "shopify_manager")
        )
        self.agents["data_analyst"] = create_data_analyst_agent(
            filter_tools_for_agent(self.all_mcp_tools, "data_analyst")
        )
        
        # Start with Triage
        self.current_agent = self.agents["triage"]
        return f"Initialized with {len(self.all_mcp_tools)} tools. Starting with {self.current_agent.name} Agent."
    
    def switch_agent(self, agent_key: str, context: str = "") -> str:
        """Switch to a different agent."""
        if agent_key in self.agents:
            old_name = self.current_agent.name if self.current_agent else "None"
            self.current_agent = self.agents[agent_key]
            msg = f"🔄 Handoff: {old_name} → {self.current_agent.name}"
            if context:
                msg += f" | Context: {context}"
            self.tool_call_log.append(msg)
            return msg
        return "Agent not found"
    
    def execute_tool(self, function_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool call (simulated for now, actual MCP integration later)."""
        # Log the tool call
        log_msg = f"🔧 {function_name}({json.dumps(arguments, indent=2)})"
        self.tool_call_log.append(log_msg)
        
        # Handle handoff tools
        if function_name == "handoff_to_shopify_manager":
            return self.switch_agent("shopify_manager", arguments.get("context", ""))
        elif function_name == "handoff_to_data_analyst":
            return self.switch_agent("data_analyst", arguments.get("context", ""))
        elif function_name == "handoff_to_triage":
            return self.switch_agent("triage", arguments.get("summary", ""))
        
        # For actual Shopify tools, inject shop domain
        if "shop" not in arguments:
            arguments["shop"] = self.shop_domain
        
        # Execute via Real MCP Client
        return self.mcp_client.call_tool(function_name, arguments)
    
    def process_tool_calls(self, tool_calls) -> List[Dict[str, Any]]:
        """Process tool calls and return results."""
        results = []
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            
            # Type coercion: LLM sometimes sends strings instead of integers
            int_fields = ["limit", "product_id", "variant_id", "stock"]
            for field in int_fields:
                if field in arguments and isinstance(arguments[field], str):
                    try:
                        arguments[field] = int(arguments[field])
                    except ValueError:
                        pass
            
            result = self.execute_tool(function_name, arguments)
            
            results.append({
                "tool_call_id": tool_call.id,
                "role": "tool",
                "content": result
            })
        
        return results
    
    def chat(self, user_message: str) -> str:
        """Process a user message and return the response."""
        # Clear tool call log for this turn
        self.tool_call_log = []
        
        # Add user message to history
        self.conversation_history.append({"role": "user", "content": user_message})
        
        # Build messages for API call
        messages = [
            {"role": "system", "content": self.current_agent.system_prompt}
        ] + self.conversation_history
        
        try:
            # Call LLM
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=self.current_agent.tools if self.current_agent.tools else None,
                tool_choice="auto" if self.current_agent.tools else None
            )
            
            assistant_message = response.choices[0].message
            
            # Process tool calls if any
            max_iterations = 5
            iteration = 0
            
            while assistant_message.tool_calls and iteration < max_iterations:
                iteration += 1
                
                # Add assistant message with tool calls to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        } for tc in assistant_message.tool_calls
                    ]
                })
                
                # Process tools
                tool_results = self.process_tool_calls(assistant_message.tool_calls)
                
                # Add tool results to history
                for result in tool_results:
                    self.conversation_history.append(result)
                
                # Call LLM again with updated context
                messages = [
                    {"role": "system", "content": self.current_agent.system_prompt}
                ] + self.conversation_history
                
                response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=messages,
                    tools=self.current_agent.tools if self.current_agent.tools else None,
                    tool_choice="auto" if self.current_agent.tools else None
                )
                
                assistant_message = response.choices[0].message
            
            # Add final response to history
            final_content = assistant_message.content or ""
            self.conversation_history.append({"role": "assistant", "content": final_content})
            
            return final_content
            
        except Exception as e:
            error_msg = f"Error communicating with LLM: {str(e)}"
            self.conversation_history.append({"role": "assistant", "content": error_msg})
            return error_msg
    
    def get_tool_log(self) -> List[str]:
        """Get the tool call log for the last turn."""
        return self.tool_call_log
