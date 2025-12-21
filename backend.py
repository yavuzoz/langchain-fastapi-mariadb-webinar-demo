import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import APIKeyHeader
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_mariadb import MariaDBStore
import mariadb

# Environment variables
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "demo")

# Embedding model
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/embedding-001")
EMBEDDING_LENGTH = int(os.getenv("EMBEDDING_LENGTH", 768))

# API security
DEMO_API_KEY = os.getenv("DEMO_API_KEY", "demo-key-123")
api_key_header = APIKeyHeader(name="X-API-Key")

# Logging
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# API key verification
def verify_api_key(api_key: str = Depends(api_key_header)):
    if api_key != DEMO_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

# Lifespan event
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize connections
    app.state.connection = None
    app.state.vector_store = None
    
    try:
        # MariaDB connection
        app.state.connection = mariadb.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
        log.info("Database connection successful")
        
        # Google AI Embeddings
        google_api_key = os.getenv("GOOGLE_API_KEY")
        if google_api_key and google_api_key.startswith("AIza"):
            app.state.embeddings = GoogleGenerativeAIEmbeddings(
                model=EMBEDDING_MODEL,
                google_api_key=google_api_key
            )
            
            # MariaDB Vector Store
            app.state.vector_store = MariaDBStore(
                embeddings=app.state.embeddings,
                embedding_length=EMBEDDING_LENGTH,
                datasource=f"mariadb+mariadbconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            )
            log.info("Vector store initialized")
        else:
            log.warning("Google API key not found - vector search disabled")
            
    except Exception as e:
        log.error(f"Initialization error: {e}")
    
    yield
    
    # Cleanup
    if app.state.connection:
        app.state.connection.close()

app = FastAPI(lifespan=lifespan)

# Get all products
@app.get("/products")
def get_products():
    if not app.state.connection:
        raise HTTPException(status_code=500, detail="Database not available")
    
    try:
        cursor = app.state.connection.cursor()
        cursor.execute("SELECT id, name FROM products;")
        products = cursor.fetchall()
        return [{"id": id, "name": name} for id, name in products]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

# Text search endpoint (LIKE based)
@app.get("/products/text-search")
def text_search(query: str):
    if not app.state.connection:
        raise HTTPException(status_code=500, detail="Database not available")
    
    try:
        cursor = app.state.connection.cursor()
        cursor.execute(
            "SELECT id, name FROM products WHERE name LIKE ? LIMIT 10;", 
            (f"%{query}%",)
        )
        results = cursor.fetchall()
        return [{"id": id, "name": name} for id, name in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {e}")

# Product ingestion endpoint
@app.post("/ingest-products")
def ingest_products(_: str = Depends(verify_api_key)):
    if not app.state.vector_store:
        raise HTTPException(status_code=500, detail="Vector store not available")
    
    try:
        cursor = app.state.connection.cursor()
        cursor.execute("SELECT id, name FROM products;")
        products = cursor.fetchall()
        
        texts = [f"Product: {name} (ID: {id})" for id, name in products]
        metadatas = [{"id": id, "name": name} for id, name in products]
        
        app.state.vector_store.add_texts(texts=texts, metadatas=metadatas)
        
        return {"message": f"Successfully ingested {len(products)} products"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion error: {e}")

# AI semantic search endpoint
@app.get("/search-products")
def search_products(search_query: str, k: int = 10, _: str = Depends(verify_api_key)):
    if not app.state.vector_store:
        raise HTTPException(status_code=500, detail="Vector store not available")
    
    try:
        documents = app.state.vector_store.similarity_search(search_query, k)
        results = [
            {
                "id": doc.metadata.get("id"),
                "name": doc.metadata.get("name"),
                "content": doc.page_content,
            }
            for doc in documents
        ]
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {e}")

# Health check
@app.get("/")
def health_check():
    return {
        "status": "healthy",
        "database": "connected" if app.state.connection else "disconnected",
        "vector_store": "enabled" if app.state.vector_store else "disabled"
    }

def main():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    main()