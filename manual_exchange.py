import os
import urllib.parse
import httpx
from dotenv import load_dotenv
import json
import asyncio

load_dotenv()

TOKEN_FILE = "tokens.json"
CLIENT_ID = os.getenv("SHOPIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SHOPIFY_CLIENT_SECRET")

def save_token(shop, token):
    tokens = {}
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r") as f:
                tokens = json.load(f)
        except:
            pass
    tokens[shop] = token
    with open(TOKEN_FILE, "w") as f:
        json.dump(tokens, f, indent=2)
    print(f"✅ Saved token for {shop}!")

async def exchange(url_or_code):
    # Extract code and shop from URL if provided
    if "http" in url_or_code:
        parsed = urllib.parse.urlparse(url_or_code)
        params = urllib.parse.parse_qs(parsed.query)
        code = params.get("code", [None])[0]
        shop = params.get("shop", [None])[0]
    else:
        # User just pasted the code? We need the shop too usually.
        # Let's assume they paste the whole URL as requested.
        print("❌ Please paste the FULL URL starting with http...")
        return

    if not code or not shop:
        print("❌ Could not find 'code' or 'shop' in the URL.")
        return

    print(f"🔄 Exchanging code for {shop}...")
    
    access_token_url = f"https://{shop}/admin/oauth/access_token"
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": code
    }
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(access_token_url, json=payload)
        
    if resp.status_code == 200:
        data = resp.json()
        token = data.get("access_token")
        save_token(shop, token)
    else:
        print(f"❌ Failed! Status: {resp.status_code}")
        print(resp.text)

if __name__ == "__main__":
    url = input("Paste the callback URL here: ").strip()
    asyncio.run(exchange(url))
