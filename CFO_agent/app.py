"""
CFO Agent - Streamlit Frontend
A beautiful, modern UI for the Multi-Agent Orchestration System.
"""
import streamlit as st
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from CFO_agent.orchestrator import Orchestrator

# Page configuration
st.set_page_config(
    page_title="CFO Agent - Shopify AI Assistant",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern aesthetics
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Main container */
    .main .block-container {
        padding-top: 2rem;
        max-width: 1200px;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 2.5rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 20px 60px rgba(102, 126, 234, 0.3);
        position: relative;
        overflow: hidden;
    }
    
    .main-header::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
        animation: shimmer 3s infinite;
    }
    
    @keyframes shimmer {
        0%, 100% { transform: rotate(0deg); }
        50% { transform: rotate(180deg); }
    }
    
    .main-header h1 {
        color: white;
        font-size: 2.8rem;
        margin: 0;
        font-weight: 700;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
        position: relative;
        z-index: 1;
    }
    
    .main-header p {
        color: rgba(255,255,255,0.9);
        font-size: 1.15rem;
        margin-top: 0.75rem;
        font-weight: 400;
        position: relative;
        z-index: 1;
    }
    
    /* Agent badge */
    .agent-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 0.5rem 1.25rem;
        border-radius: 25px;
        font-weight: 600;
        font-size: 0.9rem;
        margin: 0.5rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    
    .agent-triage {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    .agent-shopify {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
    }
    
    .agent-analyst {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: white;
    }
    
    /* Status card */
    .status-card {
        background: linear-gradient(135deg, #1a1f2e 0%, #0e1117 100%);
        border: 1px solid #2d3748;
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .status-online {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        color: #38ef7d;
        font-weight: 600;
    }
    
    .status-online::before {
        content: '';
        width: 10px;
        height: 10px;
        background: #38ef7d;
        border-radius: 50%;
        box-shadow: 0 0 10px #38ef7d;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.7; transform: scale(1.1); }
    }
    
    /* Tool call display */
    .tool-call-box {
        background: rgba(102, 126, 234, 0.1);
        border: 1px solid rgba(102, 126, 234, 0.3);
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        font-family: 'Fira Code', 'Consolas', monospace;
        font-size: 0.85rem;
        color: #a0aec0;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #1a1f2e 0%, #0e1117 100%);
    }
    
    /* Chat input */
    .stChatInput > div {
        border-radius: 12px !important;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        background: rgba(102, 126, 234, 0.1);
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


def get_agent_badge(agent_name: str) -> str:
    """Generate HTML badge for agent name."""
    agent_class = {
        "Triage": "agent-triage",
        "ShopifyManager": "agent-shopify",
        "DataAnalyst": "agent-analyst"
    }.get(agent_name, "agent-triage")
    
    icons = {
        "Triage": "🎯",
        "ShopifyManager": "🛍️",
        "DataAnalyst": "📊"
    }
    
    return f'<span class="agent-badge {agent_class}">{icons.get(agent_name, "🤖")} {agent_name}</span>'


def initialize_session_state():
    """Initialize Streamlit session state."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = None
    if "connected" not in st.session_state:
        st.session_state.connected = False
    if "shop_domain" not in st.session_state:
        st.session_state.shop_domain = ""
    if "current_agent" not in st.session_state:
        st.session_state.current_agent = "Triage"


def render_header():
    """Render the main header."""
    st.markdown("""
    <div class="main-header">
        <h1>🏢 CFO Agent</h1>
        <p>AI-Powered Shopify Store Management with Multi-Agent Orchestration</p>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Render the sidebar with configuration and status."""
    with st.sidebar:
        st.markdown("## ⚙️ Configuration")
        
        # Shop domain input
        shop_domain = st.text_input(
            "Shopify Store Domain",
            value=st.session_state.shop_domain,
            placeholder="mystore.myshopify.com",
            help="Enter your Shopify store domain"
        )
        
        # Connect button
        if st.button("🔌 Connect", use_container_width=True, type="primary"):
            if shop_domain:
                st.session_state.shop_domain = shop_domain
                with st.spinner("Initializing agents..."):
                    orchestrator = Orchestrator(shop_domain)
                    init_msg = orchestrator.initialize()
                    st.session_state.orchestrator = orchestrator
                    st.session_state.connected = True
                    st.session_state.current_agent = orchestrator.current_agent.name
                    st.success(f"✅ {init_msg}")
            else:
                st.error("Please enter a shop domain first")
        
        # Connection status
        st.markdown("---")
        st.markdown("## 📡 Status")
        
        if st.session_state.connected:
            st.markdown('<div class="status-online">Connected</div>', unsafe_allow_html=True)
            st.caption(f"Shop: {st.session_state.shop_domain}")
        else:
            st.markdown("⚫ **Disconnected**")
            st.caption("Enter domain and click Connect")
        
        # Current agent display
        if st.session_state.connected:
            st.markdown("---")
            st.markdown("## 🤖 Active Agent")
            st.markdown(get_agent_badge(st.session_state.current_agent), unsafe_allow_html=True)
        
        # Agent descriptions
        st.markdown("---")
        st.markdown("## 📋 Agent Roster")
        
        with st.expander("🎯 Triage Agent", expanded=False):
            st.write("The orchestrator that routes requests to specialists.")
            st.caption("Skills: Intent analysis, handoffs")
        
        with st.expander("🛍️ ShopifyManager", expanded=False):
            st.write("Handles write operations on your store.")
            st.caption("Skills: Create products, update prices, edit descriptions")
        
        with st.expander("📊 DataAnalyst", expanded=False):
            st.write("Provides insights and analytics.")
            st.caption("Skills: Dashboard, orders, products, checkouts")
        
        # Clear chat button
        st.markdown("---")
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            if st.session_state.orchestrator:
                st.session_state.orchestrator.conversation_history = []
            st.rerun()


def render_chat_interface():
    """Render the main chat interface."""
    # Welcome message if not connected
    if not st.session_state.connected:
        st.info("👋 Welcome! Enter your Shopify store domain in the sidebar and click **Connect** to get started.")
        
        # Example queries
        st.markdown("### 💡 Example Queries")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
            **📊 Analytics**
            - "Show me the store dashboard"
            - "What are my recent orders?"
            - "Find products with 'jacket'"
            """)
        with col2:
            st.markdown("""
            **🛍️ Management**
            - "Create a new product called Summer Hat"
            - "Update the price of variant 123"
            - "Change the description of product 456"
            """)
        return
    
    # Display chat messages
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg["content"]
        agent = msg.get("agent", "Triage")
        tool_log = msg.get("tool_log", [])
        
        if role == "user":
            with st.chat_message("user", avatar="👤"):
                st.write(content)
        else:
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(get_agent_badge(agent), unsafe_allow_html=True)
                
                # Show tool calls if any
                if tool_log:
                    with st.expander("🔧 Tool Calls", expanded=False):
                        for log in tool_log:
                            st.markdown(f'<div class="tool-call-box">{log}</div>', unsafe_allow_html=True)
                
                st.write(content)
    
    # Chat input
    if prompt := st.chat_input("Type your message here...", key="chat_input"):
        # Add user message
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })
        
        with st.chat_message("user", avatar="👤"):
            st.write(prompt)
        
        # Process with orchestrator
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Thinking..."):
                try:
                    response = st.session_state.orchestrator.chat(prompt)
                    agent_name = st.session_state.orchestrator.current_agent.name
                    tool_log = st.session_state.orchestrator.get_tool_log()
                    st.session_state.current_agent = agent_name
                except Exception as e:
                    response = f"Error: {e}"
                    agent_name = "Triage"
                    tool_log = []
                
                st.markdown(get_agent_badge(agent_name), unsafe_allow_html=True)
                
                # Show tool calls if any
                if tool_log:
                    with st.expander("🔧 Tool Calls", expanded=False):
                        for log in tool_log:
                            st.markdown(f'<div class="tool-call-box">{log}</div>', unsafe_allow_html=True)
                
                st.write(response)
                
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response,
                    "agent": agent_name,
                    "tool_log": tool_log
                })


def main():
    """Main application entry point."""
    initialize_session_state()
    render_header()
    render_sidebar()
    render_chat_interface()


if __name__ == "__main__":
    main()
