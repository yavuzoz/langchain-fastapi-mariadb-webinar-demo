import mariadb
from fastapi import FastAPI
import os
from dotenv import load_dotenv
import traceback

load_dotenv()

app = FastAPI()

DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""
DB_DATABASE = "demo"

try:
    connection = mariadb.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_DATABASE,
    )
    print("Database connection successful!")
except mariadb.Error as e:
    print(f"Database connection error: {e}")
    connection = None

google_api_key = os.getenv("GOOGLE_API_KEY")
vector_store = None

if google_api_key and google_api_key.startswith("AIza"):
    try:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        from langchain_mariadb import MariaDBStore
        
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=google_api_key
        )
        
        vector_store = MariaDBStore(
            embeddings=embeddings,
            embedding_length=768,
            datasource=f"mariadb+mariadbconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_DATABASE}"
        )
        print("Google AI Embeddings and Vector Store loaded!")
        
    except Exception as e:
        print(f"Google AI/LangChain error: {e}")
        print(f"Error details: {traceback.format_exc()}")
        vector_store = None
else:
    print("Google API key not found - Vector search disabled")

@app.get("/products")
def get_all_products():
    if not connection:
        return {"error": "No database connection"}
    
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT id, name FROM products;")
        products = cursor.fetchall()
        
        # Sadece id ve name döndür - daha basit
        return [{"id": id, "name": name} for id, name in products]
        
    except Exception as e:
        print(f"Error in /products: {e}")
        print(f"Error details: {traceback.format_exc()}")
        return {"error": f"Database error: {str(e)}"}

@app.get("/products/debug")
def debug_products():
    """Basit debug endpoint"""
    if not connection:
        return {"error": "No database connection"}
    
    try:
        cursor = connection.cursor()
        
        # Tablo var mı kontrol et
        cursor.execute("SHOW TABLES LIKE 'products';")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            return {"error": "Products table does not exist"}
        
        # Sadece ilk 5 kaydı getir
        cursor.execute("SELECT id, name FROM products LIMIT 5;")
        sample_products = cursor.fetchall()
        
        return {
            "table_exists": True,
            "sample_products": [{"id": id, "name": name} for id, name in sample_products]
        }
        
    except Exception as e:
        print(f"Error in /products/debug: {e}")
        return {"error": f"Debug error: {str(e)}"}

@app.get("/products/text-search")
def text_search(query: str):
    if not connection:
        return {"error": "No database connection"}
    
    try:
        cursor = connection.cursor()
        
        # Önce basit LIKE search yapalım
        cursor.execute(
            "SELECT id, name FROM products WHERE name LIKE ? LIMIT 10;", 
            (f"%{query}%",)
        )
        results = cursor.fetchall()
        return [{"id": id, "name": name} for id, name in results]
        
    except Exception as e:
        print(f"Error in text-search: {e}")
        return {"error": f"Search error: {str(e)}"}

@app.get("/")
def read_root():
    return {
        "database": "connected" if connection else "disconnected", 
        "vector_store": "enabled" if vector_store else "disabled",
        "message": "FastAPI Products API running!",
        "debug_endpoints": [
            "/products/debug",
            "/products",
            "/products/text-search?query=your_search"
        ]
    }