from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.tasklists import tasklists_plugin
from mdit_py_plugins.container import container_plugin
from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.formatters import HtmlFormatter

def highlight_code(code, name, attrs):
    """
    Подсветка синтаксиса с использованием Pygments.
    """
    if name:
        try:
            lexer = get_lexer_by_name(name)
        except ValueError:
            lexer = guess_lexer(code)
    else:
        lexer = guess_lexer(code)
        
    # Используем cssclass='codehilite', чтобы совпадало с тем, что было раньше,
    # или просто генерируем стандартные классы.
    formatter = HtmlFormatter(cssclass='codehilite', wrapcode=False)
    return highlight(code, lexer, formatter)

class Renderer:
    def __init__(self):
        self.md = (
            MarkdownIt(
                "commonmark", 
                {
                    "html": True, 
                    "breaks": True, 
                    "linkify": True,
                    "highlight": highlight_code
                }
            )
            .use(footnote_plugin)
            .use(tasklists_plugin)
            .enable("fence")
            .enable("table")
        )
        
        # Override fence renderer for mermaid
        self.original_fence = self.md.renderer.rules["fence"]
        self.md.renderer.rules["fence"] = self.render_fence

    def render_fence(self, tokens, idx, options, env):
        token = tokens[idx]
        info = token.info.strip()
        
        if info == 'mermaid':
            return f'<div class="mermaid">\n{token.content}\n</div>'
            
        return self.original_fence(tokens, idx, options, env)

    def _preserve_whitespace(self, text: str) -> str:
        """
        Заменяет пустые строки на строки с &nbsp; (вне блоков кода),
        чтобы Markdown не схлопывал их, и они занимали место в Preview.
        """
        lines = text.split('\n')
        processed = []
        in_fence = False
        fence_char = None
        
        for line in lines:
            stripped = line.strip()
            
            # Check for fence start/end (``` or ~~~)
            if stripped.startswith('```') or stripped.startswith('~~~'):
                if not in_fence:
                    in_fence = True
                    fence_char = stripped[:3]
                elif stripped.startswith(fence_char): # Closing fence must match opening char
                    in_fence = False
                    fence_char = None
            
            if not in_fence:
                if not stripped:
                    # Пустая строка -> строка с неразрывным пробелом.
                    # Это заставит рендерер создать отдельный параграф <p>&nbsp;</p>,
                    # который визуально займет место.
                    processed.append("&nbsp;")
                    continue
            
            processed.append(line)
            
        return '\n'.join(processed)

    def get_pygments_css(self, style='friendly'):
        return HtmlFormatter(style=style, cssclass='codehilite').get_style_defs('.codehilite')

    def render_parts(self, text: str, theme: dict) -> dict:
        """
        Возвращает составные части HTML для частичного обновления.
        """
        # --- Pre-process to preserve visual whitespace ---
        # Markdown by default ignores empty lines. We replace them with <br> 
        # (outside of code blocks) to make the preview scroll naturally with the editor.
        processed_text = self._preserve_whitespace(text)
        
        content_html = self.md.render(processed_text)
        
        mermaid_theme = theme.get("mermaid_theme", "default")
        mermaid_cdn = "https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"
        
        has_mermaid = "class=\"mermaid\"" in content_html
        
        # Код для запуска/перезапуска Mermaid (чистый JS)
        mermaid_run_code = f"""
            if (window.mermaid) {{
                try {{
                    mermaid.initialize({{
                        startOnLoad: false,
                        theme: '{mermaid_theme}'
                    }});
                    mermaid.run();
                }} catch (e) {{
                    console.error('Mermaid error:', e);
                }}
            }}
        """

        # HTML-теги для статического документа (export / full reload)
        mermaid_html_tags = ""
        if has_mermaid:
            mermaid_init_script = f"""
            <script>
                document.addEventListener('DOMContentLoaded', function() {{
                    {mermaid_run_code}
                }});
            </script>
            """
            mermaid_html_tags = f'<script src="{mermaid_cdn}"></script>\n{mermaid_init_script}'

        css = theme.get("css", "")
        
        return {
            "body": content_html,
            "css": css,
            "js_html": mermaid_html_tags,    # Для вставки в <head> (теги <script>)
            "js_run": mermaid_run_code,      # Для выполнения через runJavaScript
            "mermaid_cdn": mermaid_cdn,
            "has_mermaid": has_mermaid
        }

    def render_markdown(self, text: str, theme: dict, for_export: bool = False) -> str:
        """
        Возвращает ПОЛНЫЙ HTML документ.
        """
        parts = self.render_parts(text, theme)
        
        full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style id="custom-style">
{parts['css']}
</style>
{parts['js_html']}
</head>
<body>
<div class="markdown-body" id="content">
{parts['body']}
</div>
</body>
</html>"""

        return full_html
