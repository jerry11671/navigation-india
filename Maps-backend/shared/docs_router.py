"""
Custom documentation router for serving architecture documentation within Swagger.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pathlib import Path

docs_router = APIRouter()


@docs_router.get("/docs/architecture", response_class=HTMLResponse, tags=["🧠 System Intelligence"])
async def get_architecture_docs():
    """
    Serve architecture documentation as HTML within Swagger UI.
    
    Returns:
        HTML content of ARCHITECTURE.md
    """
    try:
        # Try to read ARCHITECTURE.md from project root
        arch_path = Path(__file__).parent.parent / "ARCHITECTURE.md"
        
        if arch_path.exists():
            content = arch_path.read_text(encoding="utf-8")
            
            # Convert markdown to HTML (simple conversion)
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Navigate Architecture Documentation</title>
                <style>
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        max-width: 1200px;
                        margin: 0 auto;
                        padding: 20px;
                        line-height: 1.6;
                    }}
                    h1, h2, h3 {{
                        color: #333;
                        margin-top: 30px;
                    }}
                    code {{
                        background: #f4f4f4;
                        padding: 2px 6px;
                        border-radius: 3px;
                        font-family: 'Courier New', monospace;
                    }}
                    pre {{
                        background: #f4f4f4;
                        padding: 15px;
                        border-radius: 5px;
                        overflow-x: auto;
                    }}
                    .highlight {{
                        background: #fff3cd;
                        padding: 2px 4px;
                    }}
                </style>
            </head>
            <body>
                {_markdown_to_html(content)}
            </body>
            </html>
            """
            return HTMLResponse(content=html_content)
        else:
            return HTMLResponse(
                content="<h1>Architecture Documentation</h1><p>ARCHITECTURE.md not found.</p>",
                status_code=404
            )
    except Exception as e:
        return HTMLResponse(
            content=f"<h1>Error</h1><p>Failed to load architecture documentation: {str(e)}</p>",
            status_code=500
        )


def _markdown_to_html(markdown: str) -> str:
    """
    Simple markdown to HTML converter.
    
    Args:
        markdown: Markdown content
        
    Returns:
        HTML content
    """
    import re
    
    # Headers
    markdown = re.sub(r'^# (.*)$', r'<h1>\1</h1>', markdown, flags=re.MULTILINE)
    markdown = re.sub(r'^## (.*)$', r'<h2>\1</h2>', markdown, flags=re.MULTILINE)
    markdown = re.sub(r'^### (.*)$', r'<h3>\1</h3>', markdown, flags=re.MULTILINE)
    
    # Code blocks
    markdown = re.sub(r'```(\w+)?\n(.*?)```', r'<pre><code>\2</code></pre>', markdown, flags=re.DOTALL)
    
    # Inline code
    markdown = re.sub(r'`([^`]+)`', r'<code>\1</code>', markdown)
    
    # Bold
    markdown = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', markdown)
    
    # Links
    markdown = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'<a href="\2">\1</a>', markdown)
    
    # Lists
    lines = markdown.split('\n')
    html_lines = []
    in_list = False
    
    for line in lines:
        if line.strip().startswith('- '):
            if not in_list:
                html_lines.append('<ul>')
                in_list = True
            html_lines.append(f'<li>{line.strip()[2:]}</li>')
        else:
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            if line.strip():
                html_lines.append(f'<p>{line}</p>')
            else:
                html_lines.append('<br>')
    
    if in_list:
        html_lines.append('</ul>')
    
    return '\n'.join(html_lines)

