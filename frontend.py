import logging
import os
import random
from typing import Dict, List, Optional

import httpx
from nicegui import ui

# API configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
DEMO_API_KEY = os.getenv("DEMO_API_KEY", "demo-key-123")

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(levelname)s: %(message)s",
)
log = logging.getLogger(__name__)

# Product categories
CATEGORIES = ["All", "Camping", "Hiking", "Climbing", "Water Sports", "Winter Sports"]


class OutdoorGearStore:
    def __init__(self):
        self.current_query = ""
        self.current_category = "All"
        self.search_results = []

    async def search_products(self, query: str, category: str = "All", k: int = 10) -> Optional[List[Dict]]:
        """Search products using the FastAPI backend"""
        try:
            headers = {"X-API-Key": DEMO_API_KEY}
            params = {"search_query": query, "k": k}
            
            # Only add category if not "All"
            if category != "All":
                params["category"] = category

            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{API_BASE_URL}/search-products",
                    headers=headers,
                    params=params,
                    timeout=30.0,
                )

            if response.status_code == 200:
                data = response.json()
                return data.get("results", [])
            else:
                log.error(f"API error: {response.status_code} - {response.text}")
                ui.notify(f"Search failed: {response.status_code}", type="negative")
                return None

        except httpx.TimeoutException:
            log.error("Search request timed out")
            ui.notify("Search timed out. Please try again.", type="negative")
            return None
        except Exception as e:
            log.error(f"Search error: {e}")
            ui.notify("An error occurred during search", type="negative")
            return None

    async def get_all_products(self) -> Optional[List[Dict]]:
        """Get all products for initial display"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{API_BASE_URL}/products", timeout=10.0)
            
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            log.error(f"Error getting products: {e}")
            return None

    def create_product_card(self, product: Dict) -> None:
        """Create a product card UI component"""
        # Outdoor gear icons
        outdoor_icons = ["🏔️", "⛺", "🎒", "🥾", "🧗", "🏕️", "🔦", "🧭", "⛷️", "🏂"]
        icon = random.choice(outdoor_icons)

        with ui.card().classes("w-full shadow-lg hover:shadow-xl transition-shadow duration-300"):
            # Product header with icon
            with ui.card_section().classes("p-4 pb-2"):
                with ui.row().classes("items-center gap-3"):
                    ui.label(icon).classes("text-2xl")
                    ui.label(product.get("name", "Unknown Product")).classes("text-lg font-bold text-gray-800")
            
            # Product content
            with ui.card_section().classes("pt-2 pb-4 flex-grow"):
                if "description" in product:
                    description = product.get("description", "")
                    if len(description) > 120:
                        description = description[:120] + "..."
                    ui.label(description).classes("text-sm text-gray-600")
                elif "content" in product:
                    content = product.get("content", "")
                    if len(content) > 120:
                        content = content[:120] + "..."
                    ui.label(content).classes("text-sm text-gray-600")
                else:
                    ui.label("No description available").classes("text-sm text-gray-400")
            
            # Product actions
            with ui.card_actions().classes("px-4 pb-4"):
                with ui.row().classes("w-full justify-between"):
                    ui.button("View Details", icon="visibility", color="primary").on(
                        "click", lambda _, p=product: self.show_product_details(p)
                    )
                    ui.button("Add to Cart", icon="shopping_cart").on(
                        "click", lambda: ui.notify("Added to cart!", type="positive")
                    )

    def show_product_details(self, product: Dict) -> None:
        """Show detailed product information in a dialog"""
        with ui.dialog() as dialog, ui.card().classes("w-full max-w-2xl"):
            with ui.card_section().classes("p-6"):
                # Header
                with ui.row().classes("items-center justify-between mb-4"):
                    ui.label("Product Details").classes("text-2xl font-bold")
                    ui.button(icon="close", on_click=dialog.close).props("flat dense")
                
                ui.separator()
                
                # Content
                with ui.column().classes("gap-4 mt-4"):
                    ui.label(product.get("name", "Unknown Product")).classes("text-xl font-semibold")
                    
                    if "description" in product:
                        ui.label("Description:").classes("text-lg font-medium")
                        ui.label(product.get("description")).classes("text-gray-700")
                    elif "content" in product:
                        ui.label("Details:").classes("text-lg font-medium")
                        ui.label(product.get("content")).classes("text-gray-700")
                    
                    if product.get("id"):
                        ui.label(f"Product ID: {product['id']}").classes("text-sm text-gray-500")
                
                # Actions
                with ui.row().classes("justify-end gap-2 mt-6"):
                    ui.button("Add to Cart", icon="shopping_cart", color="primary")
                    ui.button("Close", on_click=dialog.close)

        dialog.open()

    async def perform_search(self, query_input, category_select, results_container) -> None:
        """Perform search and update results"""
        query = query_input.value.strip()
        category = category_select.value

        # Show loading state
        results_container.clear()
        with results_container:
            ui.spinner(size="lg").classes("mx-auto")
            ui.label("Searching products...").classes("text-center mt-2 text-gray-600")

        # Perform search
        results = await self.search_products(query, category)

        # Update results
        results_container.clear()

        if results is None:
            with results_container:
                ui.label("Search failed. Please try again.").classes("text-center text-red-500 text-lg")
            return

        if not results:
            with results_container:
                ui.label("No products found matching your search.").classes("text-center text-gray-500 text-lg")
                ui.label("Try different keywords or browse all products.").classes("text-center text-gray-400")
            return

        self.search_results = results

        with results_container:
            # Results header
            with ui.row().classes("justify-between items-center mb-6 w-full"):
                ui.label(f"Found {len(results)} products").classes("text-xl font-bold")
            
            # Product grid
            with ui.grid().classes("grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 w-full"):
                for product in results:
                    self.create_product_card(product)

    async def show_all_products(self, results_container) -> None:
        """Show all products"""
        results_container.clear()
        with results_container:
            ui.spinner(size="lg").classes("mx-auto")
            ui.label("Loading products...").classes("text-center mt-2 text-gray-600")

        products = await self.get_all_products()

        results_container.clear()

        if not products:
            with results_container:
                ui.label("No products available.").classes("text-center text-gray-500 text-lg")
            return

        with results_container:
            ui.label(f"All Products ({len(products)} items)").classes("text-xl font-bold mb-6")
            
            with ui.grid().classes("grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6 w-full"):
                for product in products[:50]:  # Limit to first 50 products
                    self.create_product_card(product)

    def create_search_interface(self) -> None:
        """Create the main search interface"""
        # Add global CSS
        ui.add_head_html("""
            <style>
                body {
                    margin: 0;
                    padding: 0;
                    font-family: 'Inter', sans-serif;
                }
                .nicegui-content {
                    padding: 0 !important;
                }
            </style>
        """)

        # Header
        with ui.header().classes("bg-blue-800 text-white items-center justify-between px-6 py-4 shadow-lg"):
            with ui.row().classes("items-center gap-4"):
                ui.label("🏔️ Outdoor Gear Store").classes("text-2xl font-bold")
                
            with ui.row().classes("items-center gap-4"):
                ui.button(icon="shopping_cart", color="white").props("flat")
                ui.button(icon="person", color="white").props("flat")

        # Main content
        with ui.column().classes("w-full max-w-7xl mx-auto p-6 gap-8"):
            # Hero section
            with ui.column().classes("text-center gap-4 mb-8"):
                ui.label("Discover Your Next Adventure").classes("text-4xl font-bold text-gray-800")
                ui.label("Find the perfect outdoor gear for hiking, camping, climbing and more").classes("text-xl text-gray-600")
            
            # Search section
            with ui.card().classes("w-full shadow-xl p-6"):
                with ui.column().classes("gap-4 w-full"):
                    ui.label("Search Products").classes("text-2xl font-bold text-center")
                    
                    with ui.row().classes("w-full gap-4 items-end justify-center"):
                        # Category select
                        category_select = ui.select(
                            options=CATEGORIES, 
                            value="All",
                            label="Category"
                        ).classes("w-48")
                        
                        # Search input
                        query_input = ui.input(
                            placeholder="Search for products...",
                            on_keydown=lambda e: self.perform_search(query_input, category_select, results_container) if e.key == 'Enter' else None
                        ).classes("flex-1 min-w-64").props('outlined')
                        
                        # Search button
                        ui.button("Search", icon="search", color="primary").on(
                            "click", lambda: self.perform_search(query_input, category_select, results_container)
                        )
                    
                    # Browse all button
                    with ui.row().classes("justify-center"):
                        ui.button("Browse All Products", icon="list", color="green").on(
                            "click", lambda: self.show_all_products(results_container)
                        )

            # Results container
            results_container = ui.column().classes("w-full")

        # Footer
        with ui.footer().classes("bg-gray-800 text-white p-8 w-full"):
            with ui.column().classes("w-full max-w-7xl mx-auto gap-4"):
                with ui.row().classes("justify-between items-start"):
                    with ui.column().classes("gap-2"):
                        ui.label("Outdoor Gear Store").classes("text-xl font-bold")
                        ui.label("Your adventure starts here")
                    
                    with ui.column().classes("gap-2"):
                        ui.label("Powered by").classes("text-sm")
                        ui.label("FastAPI + MariaDB + NiceGUI").classes("text-xs text-gray-400")
                
                ui.separator().classes("bg-gray-600")
                ui.label("© 2024 Outdoor Gear Store. All rights reserved.").classes("text-center text-sm text-gray-400")

    def run_app(self) -> None:
        """Run the NiceGUI application"""
        # Set colors
        ui.colors(
            primary="#1e40af",  # Blue
            secondary="#059669",  # Green
            accent="#7c3aed",  # Purple
        )

        # Create interface
        self.create_search_interface()

        # Run app
        ui.run(
            title="Outdoor Gear Store",
            favicon="🏔️",
            host="0.0.0.0",
            port=8080,
            show=True,
            reload=False
        )


def main():
    """Main entry point"""
    log.info("Starting Outdoor Gear Store frontend...")
    store = OutdoorGearStore()
    store.run_app()


if __name__ == "__main__":
    main()