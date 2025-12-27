"""
Configuration for Groq LLM client using OpenAI SDK compatibility.
"""
import os
import openai
from dotenv import load_dotenv

load_dotenv()

# Groq Client Setup
client = openai.OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.environ.get("GROQ_API_KEY")
)

MODEL_NAME = "llama-3.3-70b-versatile"  # Current recommended model with tool support
