"""
Dynamic Swagger UI customization with RBAC-based navigation injection.

Generates custom Swagger HTML with role-based navigation bar.
"""

from typing import Optional, Dict
from shared.rbac import AdminRole, has_permission, get_allowed_dashboards


def generate_swagger_html(
    openapi_schema: Dict,
    role: Optional[AdminRole],
    dashboard_urls: Dict[str, str]
) -> str:
    """
    Generate custom Swagger HTML with RBAC-based navigation.
    
    Args:
        openapi_schema: OpenAPI schema dictionary
        role: AdminRole or None
        dashboard_urls: Dictionary of dashboard name -> URL
        
    Returns:
        Custom Swagger HTML string
    """
    import json
    
    # Base Swagger UI HTML template
    swagger_html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Navigate Gateway API</title>
    <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui.css" />
    <style>
        .swagger-ui .topbar { display: none; }
        .nav-bar {
            background: #1f2937;
            padding: 1rem;
            display: flex;
            gap: 1rem;
            align-items: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .nav-bar a {
            color: #fff;
            text-decoration: none;
            padding: 0.5rem 1rem;
            border-radius: 4px;
            transition: background 0.2s;
        }
        .nav-bar a:hover {
            background: #374151;
        }
        .nav-bar .logo {
            font-weight: bold;
            font-size: 1.25rem;
            margin-right: auto;
        }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-bundle.js"></script>
    <script src="https://unpkg.com/swagger-ui-dist@5.9.0/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {
            const ui = SwaggerUIBundle({
                url: '/openapi.json',
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout"
            });
        };
    </script>
</body>
</html>
"""
    
    # Generate navigation bar based on role
    nav_items = []
    
    if role:
        allowed_dashboards = get_allowed_dashboards(role)
        
        # Add dashboard links based on permissions
        if "grafana" in allowed_dashboards and "grafana" in dashboard_urls:
            nav_items.append(f'<a href="{dashboard_urls["grafana"]}" target="_blank">Grafana</a>')
        
        if has_permission(role, "swagger_nav_offers") and "offers" in dashboard_urls:
            nav_items.append(f'<a href="{dashboard_urls["offers"]}" target="_blank">Offers</a>')
        
        if has_permission(role, "swagger_nav_vehicle_config") and "vehicle-config" in dashboard_urls:
            nav_items.append(f'<a href="{dashboard_urls["vehicle-config"]}" target="_blank">Vehicle Config</a>')
    
    # Inject navigation bar if items exist
    if nav_items:
        nav_html = f"""
    <div class="nav-bar">
        <div class="logo">Navigate Gateway</div>
        {''.join(nav_items)}
    </div>
"""
        # Insert nav bar after opening body tag
        swagger_html = swagger_html.replace("<body>", f"<body>{nav_html}")
    
    return swagger_html


def sanitize_swagger_schema(
    schema: Dict,
    role: Optional[AdminRole]
) -> Dict:
    """
    Sanitize OpenAPI schema based on role permissions.
    
    Removes endpoints that the role doesn't have access to.
    
    Args:
        schema: OpenAPI schema dictionary
        role: AdminRole or None
        
    Returns:
        Sanitized schema
    """
    if not role:
        # Remove all endpoints except public ones
        if "paths" in schema:
            schema["paths"] = {}
        return schema
    
    # Admin-1: Only document validation endpoints
    if role == AdminRole.ADMIN_1:
        if "paths" in schema:
            allowed_paths = {}
            for path, methods in schema["paths"].items():
                if "/verify" in path or "/validation" in path:
                    allowed_paths[path] = methods
            schema["paths"] = allowed_paths
    
    return schema
