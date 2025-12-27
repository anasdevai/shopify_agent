import json
import os

TOKEN_FILE = "tokens.json"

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
    print(f"✅ Successfully saved token for {shop}!")

def main():
    print("--- Manual Token Setup ---")
    shop = input("Enter your shop domain (e.g. vtkji0-p9.myshopify.com): ").strip()
    token = input("Enter your Admin API Access Token (starts with shpat_...): ").strip()
    
    if not shop or not token:
        print("❌ Error: Shop and Token are required.")
        return
        
    save_token(shop, token)

if __name__ == "__main__":
    main()
