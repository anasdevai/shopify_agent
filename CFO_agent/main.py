"""
CFO Agent - Multi-Agent Orchestration System
Entry point for the Swarm-pattern agent system.
"""
import asyncio
from .mcp_client import get_mcp_session
from .orchestrator import Orchestrator


async def main():
    """Main entry point."""
    print("=" * 60)
    print("🏢 CFO Agent - Shopify Multi-Agent System")
    print("=" * 60)
    
    # Get shop domain from user
    shop_domain = input("Enter your Shopify store domain (e.g., mystore.myshopify.com): ").strip()
    if not shop_domain:
        shop_domain = "demo.myshopify.com"
        print(f"Using default: {shop_domain}")
    
    print("\nConnecting to MCP server...")
    
    async with get_mcp_session() as session:
        orchestrator = Orchestrator(session, shop_domain)
        await orchestrator.initialize()
        
        print("\n" + "=" * 60)
        print("Ready! Type your request (or 'quit' to exit)")
        print("=" * 60 + "\n")
        
        while True:
            try:
                user_input = input(f"[{orchestrator.current_agent.name}] You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ["quit", "exit", "q"]:
                    print("Goodbye! 👋")
                    break
                
                response = await orchestrator.chat(user_input)
                print(f"\n[{orchestrator.current_agent.name}] Agent: {response}\n")
                
            except KeyboardInterrupt:
                print("\nGoodbye! 👋")
                break
            except Exception as e:
                print(f"Error: {e}")


def run():
    """Synchronous wrapper for the async main function."""
    asyncio.run(main())


if __name__ == "__main__":
    run()
