# luna_custom/html_injector.py
# Middleware to inject custom UI scripts without modifying core templates

import os
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

class CustomUIInjector(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Only inject into HTML responses
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            return response
        
        # Read response body
        body = b""
        async for chunk in response.body_iterator:
            body += chunk
        
        # Inject script tag before closing body tag
        script_tag = '<script src="/custom/static/custom-ui.js" defer></script>'
        
        if b"</body>" in body:
            body = body.replace(b"</body>", script_tag.encode() + b"</body>")
        else:
            # If no </body>, append to end
            body += script_tag.encode()
        
        # Create new response with modified body
        headers = dict(response.headers)
        headers.pop("content-length", None)  # Will be recalculated
        
        return Response(
            content=body,
            status_code=response.status_code,
            headers=headers,
            media_type=response.media_type
        )

def register_custom_ui(app):
    """Register the UI injection middleware and static file mount"""
    from fastapi.staticfiles import StaticFiles
    
    # Mount static files
    app.mount("/custom/static", StaticFiles(directory=STATIC_DIR), name="custom-static")
    
    # Add middleware
    app.add_middleware(CustomUIInjector)
