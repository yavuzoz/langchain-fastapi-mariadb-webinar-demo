import os
import traceback
from typing import List, Dict, Optional

from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

import mariadb

load_dotenv()

app = FastAPI(title="Products API")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_DATABASE", "demo")

# Try to connect to MariaDB. If it fails, connection will be None and endpoints
# will return empty lists (useful for local dev when DB isn't running).
connection: Optional[mariadb.Connection] = None
try:
    connection = mariadb.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    print("[main] Database connection successful")
except Exception as e:
    print(f"[main] Database connection error: {e}")
    connection = None


@app.get("/products", response_model=List[Dict])
def get_products():
    """Return all products (id, name). Returns empty list if DB not available."""
    if not connection:
        # DB not available — return empty list so frontend shows friendly message
        return []

    try:
        cur = connection.cursor()
        cur.execute("SELECT id, name FROM products;")
        rows = cur.fetchall()
        return [{"id": r[0], "name": r[1]} for r in rows]
    except Exception as e:
        print(f"[main] /products error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Database error")


@app.get("/products/text-search", response_model=List[Dict])
def text_search(query: str):
    """Simple LIKE-based search on product name. Returns empty list if DB not available."""
    if not connection:
        return []

    try:
        cur = connection.cursor()
        # Use parameterized query for safety; mariadb connector uses %s placeholders
        cur.execute(
            "SELECT id, name FROM products WHERE name LIKE %s LIMIT 50;",
            (f"%{query}%",),
        )
        rows = cur.fetchall()
        return [{"id": r[0], "name": r[1]} for r in rows]
    except Exception as e:
        print(f"[main] /products/text-search error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Search error")


@app.get("/products/debug")
def debug_products():
    """Debug endpoint: returns DB connection status and a small sample if available."""
    info = {
        "db_host": DB_HOST,
        "db_port": DB_PORT,
        "db_name": DB_NAME,
        "connected": bool(connection),
    }

    if not connection:
        info["message"] = "Database not connected. Start MariaDB or update env vars."
        return info

    try:
        cur = connection.cursor()
        # Check table existence depending on MariaDB
        cur.execute("SHOW TABLES LIKE 'products';")
        exists = cur.fetchone() is not None
        info["products_table_exists"] = exists
        if exists:
            cur.execute("SELECT COUNT(1) FROM products;")
            count = cur.fetchone()[0]
            info["product_count"] = int(count)
            cur.execute("SELECT id, name FROM products LIMIT 5;")
            sample = cur.fetchall()
            info["sample_products"] = [{"id": r[0], "name": r[1]} for r in sample]
        return info
    except Exception as e:
        print(f"[main] /products/debug error: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Debug error")


@app.get("/")
def health():
    return {
        "status": "ok",
        "database_connected": bool(connection),
    }
# Text search endpoint (LIKE based)
from fastapi import FastAPI, HTTPException, Depends