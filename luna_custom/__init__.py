"""
Luna Custom Extensions - Copyright Safety & Branding Features

All custom features are isolated in this module to avoid conflicts
with upstream Luna updates. This implements a modular plugin architecture
that can be safely synced with upstream without merge conflicts.

Features:
- Copyright safety: Audio/visual transformations to avoid Content ID
- Branding: Watermark, intro/outro, lower third overlays
- Metadata: Auto title, description, thumbnail generation
"""

from fastapi import FastAPI


def register_custom_routes(app: FastAPI) -> None:
    """Register all custom API routes with Luna app."""
    from .api.routes import router
    app.include_router(router, prefix="/api/custom")
    
    print("[luna_custom] Copyright safety features loaded", flush=True)


__version__ = "1.0.0"
__all__ = ["register_custom_routes"]
