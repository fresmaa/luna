# luna_custom/__init__.py
# Custom extensions for Luna - isolated from upstream to avoid merge conflicts

from .html_injector import register_custom_ui
from .api.routes import router as custom_router

def register_custom_routes(app):
    """Register custom UI and API routes"""
    register_custom_ui(app)
    app.include_router(custom_router, prefix="/api/custom", tags=["custom"])
