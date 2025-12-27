import asyncio
import os
import json
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from fastapi import Request, HTTPException
from fastapi.responses import RedirectResponse
import httpx
from fastmcp import FastMCP
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
SHOPIFY_API_KEY = os.getenv("SHOPIFY_CLIENT_ID")
SHOPIFY_API_SECRET = os.getenv("SHOPIFY_CLIENT_SECRET")
APP_URL = os.getenv("SHOPIFY_HOST_URL", "http://localhost:8000")
REDIRECT_URI = f"{APP_URL}/oauth/callback"
SCOPES = "read_products,write_products,read_orders,read_checkouts,read_analytics"

# Token Storage (File-based for persistence across processes)
TOKEN_FILE = "tokens.json"

def load_tokens() -> Dict[str, str]:
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_token(shop: str, token: str):
    tokens = load_tokens()
    tokens[shop] = token
    with open(TOKEN_FILE, "w") as f:
        json.dump(tokens, f)

# Initialize FastMCP
mcp = FastMCP("Shopify Antigravity")

@asynccontextmanager
async def get_shopify_client(shop: str, api_version: str = "2024-01"):
    """
    Async context manager to provide an authorized httpx client for Shopify.
    """
    tokens = load_tokens()
    token = tokens.get(shop)
    if not token:
        raise ValueError(f"No access token found for shop: {shop}. Please install the app first.")

    base_url = f"https://{shop}/admin/api/{api_version}"
    headers = {
        "X-Shopify-Access-Token": token,
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(base_url=base_url, headers=headers) as client:
        yield client

# --- OAuth Flow ---

@mcp.custom_route("/", methods=["GET"])
async def root_redirect(request: Request):
    """
    Redirects root requests to the install flow.
    """
    shop = request.query_params.get("shop")
    if shop:
        return RedirectResponse(f"/install?shop={shop}")
    return {"message": "CFO Agent MCP Server Running. Please install the app via Shopify."}

@mcp.custom_route("/install", methods=["GET"])
async def install(request: Request):
    """
    Initiates the OAuth installation flow.
    """
    shop = request.query_params.get("shop")
    if not shop:
        raise HTTPException(status_code=400, detail="Missing 'shop' parameter")
    
    install_url = (
        f"https://{shop}/admin/oauth/authorize?"
        f"client_id={SHOPIFY_API_KEY}&"
        f"scope={SCOPES}&"
        f"redirect_uri={REDIRECT_URI}"
    )
    return RedirectResponse(install_url)

@mcp.custom_route("/oauth/callback", methods=["GET"])
async def oauth_callback(request: Request):
    """
    Handles the OAuth callback, exchanges code for token.
    """
    shop = request.query_params.get("shop")
    code = request.query_params.get("code")
    hmac = request.query_params.get("hmac")
    
    if not shop or not code:
         raise HTTPException(status_code=400, detail="Missing parameters")

    # Note: proper HMAC validation should be implemented here for security.
    
    access_token_url = f"https://{shop}/admin/oauth/access_token"
    payload = {
        "client_id": SHOPIFY_API_KEY,
        "client_secret": SHOPIFY_API_SECRET,
        "code": code
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(access_token_url, json=payload)
        
    if response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to get access token")
        
    save_token(shop, response.json().get("access_token"))
    return {"message": "App installed successfully!", "shop": shop}

# --- Tools ---

@mcp.tool
async def get_store_dashboard(shop: str) -> Dict[str, Any]:
    """
    A 'God Mode' dashboard that returns a high-level summary of the store.
    Fetches Order Count, Active Products, and Total Sales (from last 20 orders) in parallel.
    """
    async with get_shopify_client(shop) as client:
        async def fetch_order_count():
            resp = await client.get("/orders/count.json?status=any")
            resp.raise_for_status()
            return resp.json().get("count", 0)

        async def fetch_active_products():
            resp = await client.get("/products/count.json?status=active")
            resp.raise_for_status()
            return resp.json().get("count", 0)

        async def fetch_recent_sales():
            # Approximate 'Total Sales' from the last 20 orders
            resp = await client.get("/orders.json?status=any&limit=20&fields=total_price")
            resp.raise_for_status()
            orders = resp.json().get("orders", [])
            total_sales = sum(float(order["total_price"]) for order in orders)
            return total_sales

        try:
            order_count, product_count, sales_total = await asyncio.gather(
                fetch_order_count(),
                fetch_active_products(),
                fetch_recent_sales()
            )
            
            return {
                "dashboard": {
                    "total_orders_count": order_count,
                    "active_products_count": product_count,
                    "recent_sales_total_last_20": round(sales_total, 2)
                }
            }
        except httpx.HTTPStatusError as e:
            return {"error": f"Shopify API Error: {e.response.status_code}", "detail": str(e)}
        except Exception as e:
            return {"error": "Unexpected error", "detail": str(e)}

@mcp.tool
async def get_recent_orders(shop: str, limit: int = 10, status: str = "any") -> Dict[str, Any]:
    """
    Fetches recent orders with line items and customer names.
    """
    async with get_shopify_client(shop) as client:
        try:
            response = await client.get(f"/orders.json?status={status}&limit={limit}")
            response.raise_for_status()
            
            orders = response.json().get("orders", [])
            # Enhance/Simplify the output if needed, or return raw
            simplified_orders = []
            for order in orders:
                customer_name = "Guest"
                if "customer" in order and order["customer"]:
                    customer_name = f"{order['customer'].get('first_name', '')} {order['customer'].get('last_name', '')}".strip()
                    
                simplified_orders.append({
                    "id": order["id"],
                    "name": order["name"],
                    "total_price": order["total_price"],
                    "created_at": order["created_at"],
                    "customer": customer_name,
                    "line_items": [
                        {"title": item["title"], "quantity": item["quantity"], "price": item["price"]}
                        for item in order.get("line_items", [])
                    ]
                })
            
            return {"orders": simplified_orders}
        except httpx.HTTPStatusError as e:
            return {"error": f"Shopify API Error: {e.response.status_code} - {e.response.text}"}

@mcp.tool
async def get_products(shop: str, search_query: str) -> Dict[str, Any]:
    """
    Search products by keyword. Returns ID, Title, Price, and Inventory.
    """
    async with get_shopify_client(shop) as client:
        try:
            # Using GraphQL or REST. REST is simpler for direct fields, but search is limited. 
            # We stick to REST, listing and filtering or checking exact title? 
            # Actually, standard REST /products.json doesn't have a great deep search. 
            # Using basic title/body filter if no dedicated search endpoint is handy or just returning list.
            # NOTE: Shopify REST API doesn't have a 'q' parameter on /products.json easily. 
            # We will fetch a batch and filter in python OR use specific params if known.
            # Best practice for simple search is to use the Resource URI if possible, but let's just 
            # fetch active products and filter roughly, or assume mapped to correct params.
            # Actually, standard practice for simple search:
            response = await client.get(f"/products.json?limit=50") # Fetching a batch to filter
            response.raise_for_status()
            
            all_products = response.json().get("products", [])
            matches = []
            query_lower = search_query.lower()
            
            for p in all_products:
                if query_lower in p.get("title", "").lower() or query_lower in p.get("body_html", "").lower():
                    # Get first variant for price/inventory
                    variant = p["variants"][0] if p["variants"] else {}
                    matches.append({
                        "id": p["id"],
                        "title": p["title"],
                        "price": variant.get("price", "N/A"),
                        "inventory": variant.get("inventory_quantity", 0),
                        "status": p.get("status")
                    })
            
            return {"products": matches}
        except httpx.HTTPStatusError as e:
             return {"error": f"Shopify API Error: {e.response.status_code}"}

@mcp.tool
async def get_abandoned_checkouts(shop: str) -> Dict[str, Any]:
    """
    Fetch checkouts that were not completed.
    """
    async with get_shopify_client(shop) as client:
        try:
            response = await client.get("/checkouts.json") 
            # Note: '/checkouts.json' endpoint availability depends on the access scope and specific API version.
            # Often it's '/checkouts.json' or via orders with specific status.
            # Actually, 'checkouts' endpoint is deprecated/limited in some versions, often replaced by 'abandoned_checkouts'
            response = await client.get("/checkouts.json") # Trying standard first
            if response.status_code == 404:
                # Fallback or specific handling
                pass
            
            response.raise_for_status()
            return {"checkouts": response.json().get("checkouts", [])}
        except httpx.HTTPStatusError as e:
            return {"error": f"Shopify Error: {e.response.status_code}"}

@mcp.tool
async def create_product(shop: str, title: str, description: str, price: str, stock: int) -> Dict[str, Any]:
    """
    Create a new product with a default variant.
    """
    async with get_shopify_client(shop) as client:
        payload = {
            "product": {
                "title": title,
                "body_html": description,
                "variants": [
                    {
                        "price": price,
                        "inventory_management": "shopify",
                        "inventory_quantity": stock
                    }
                ]
            }
        }
        try:
            response = await client.post("/products.json", json=payload)
            response.raise_for_status()
            return {"product": response.json().get("product"), "status": "created"}
        except httpx.HTTPStatusError as e:
            return {"error": f"Failed to create product: {e.response.text}"}

@mcp.tool
async def update_price(shop: str, variant_id: int, new_price: str) -> Dict[str, Any]:
    """
    Update the price of a specific product variant.
    """
    async with get_shopify_client(shop) as client:
        payload = {
            "variant": {
                "id": variant_id,
                "price": new_price
            }
        }
        try:
            response = await client.put(f"/variants/{variant_id}.json", json=payload)
            response.raise_for_status()
            return {"variant": response.json().get("variant"), "status": "updated"}
        except httpx.HTTPStatusError as e:
            return {"error": f"Failed to update price: {e.response.text}"}

@mcp.tool
async def get_product_description(shop: str, product_id: int) -> Dict[str, Any]:
    """
    Get the description (body_html) of a specific product.
    """
    async with get_shopify_client(shop) as client:
        try:
            response = await client.get(f"/products/{product_id}.json")
            response.raise_for_status()
            product = response.json().get("product", {})
            return {"product_id": product.get("id"), "title": product.get("title"), "description": product.get("body_html")}
        except httpx.HTTPStatusError as e:
            return {"error": f"Failed to get product description: {e.response.text}"}

@mcp.tool
async def update_product_description(shop: str, product_id: int, description: str) -> Dict[str, Any]:
    """
    Update the description (body_html) of a specific product.
    """
    async with get_shopify_client(shop) as client:
        payload = {
            "product": {
                "id": product_id,
                "body_html": description
            }
        }
        try:
            response = await client.put(f"/products/{product_id}.json", json=payload)
            response.raise_for_status()
            return {"product": response.json().get("product"), "status": "updated"}
        except httpx.HTTPStatusError as e:
            return {"error": f"Failed to update description: {e.response.text}"}

if __name__ == "__main__":
    # Running via `uvicorn mcp_servers.main:mcp.fastapi_app` is standard for FastAPI
    # FastMCP provides run() which blocks, or we can use CLI.
    # For dev purposes in this script:
    try:
        mcp.run()
    except Exception as e:
        print(f"Server exited with error: {e}")
