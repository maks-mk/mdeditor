from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtCore import Slot, QTimer
import json

class Preview(QWebEngineView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHtml("<html><body><h3>Preview</h3></body></html>")
        self.is_loaded = False
        self.loadFinished.connect(self._on_load_finished)

    def _on_load_finished(self, ok):
        if ok:
            self.is_loaded = True

    def update_content(self, html_content, extra_css="", force_reload=False, is_dark=False):
        # --- FIX 4: Safety Check for IPC Message Size ---
        # Если HTML слишком большой (> 500KB), отправлять его через JS (json.dumps) опасно.
        # Это может вызвать зависание или IPC Error. В таком случае делаем полную перезагрузку.
        SAFE_JS_LIMIT = 500_000 
        is_too_large = len(html_content) > SAFE_JS_LIMIT

        mermaid_theme = 'dark' if is_dark else 'default'

        if self.is_loaded and not force_reload and not is_too_large:
            # Use JS to update body content to preserve scroll position
            # Use QTimer to decouple from current event loop
            
            def do_update():
                js = f"document.body.innerHTML = {json.dumps(html_content)};"
                css_js = json.dumps(extra_css)
                js += f"""
                    var style = document.getElementById('custom-style');
                    if (style) {{
                        style.innerHTML = {css_js};
                    }}
                    
                    if (window.mermaid) {{
                        try {{
                            mermaid.initialize({{ startOnLoad: false, theme: '{mermaid_theme}' }});
                        }} catch (e) {{}}
                        mermaid.run();
                    }}
                """
                self.page().runJavaScript(js)
            
            QTimer.singleShot(0, do_update)
        else:
            # Full reload
            self.is_loaded = False
            
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
                <script>
                    document.addEventListener("DOMContentLoaded", function() {{
                        if (window.mermaid) {{
                            try {{
                                mermaid.initialize({{ startOnLoad: false, theme: '{mermaid_theme}' }});
                            }} catch (e) {{}}
                            mermaid.run();
                        }}
                    }});
                </script>
                <style>
                    body {{
                        font-family: sans-serif;
                        padding: 20px;
                        line-height: 1.6;
                    }}
                    code {{
                        background-color: #f0f0f0;
                        padding: 2px 4px;
                        border-radius: 4px;
                        font-family: Consolas, monospace;
                    }}
                    pre {{
                        background-color: #f0f0f0;
                        padding: 10px;
                        border-radius: 4px;
                        overflow-x: auto;
                    }}
                    blockquote {{
                        border-left: 4px solid #ccc;
                        margin: 0;
                        padding-left: 10px;
                        color: #666;
                    }}
                    table {{
                        border-collapse: collapse;
                        width: 100%;
                    }}
                    th, td {{
                        border: 1px solid #ddd;
                        padding: 8px;
                    }}
                    tr:nth-child(even) {{background-color: #f2f2f2;}}
                    img {{
                        max-width: 100%;
                    }}
                </style>
                <style id="custom-style">
                    {extra_css}
                </style>
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            self.setHtml(full_html)

    @Slot(int, int)
    def sync_scroll(self, value, maximum):
        # Если документ короче окна редактора (maximum=0), скроллить некуда
        if self.is_loaded and maximum > 0:
            # Процент прокрутки редактора (0.0 - 1.0)
            percent = value / maximum
            
            # --- УЛУЧШЕННАЯ ФОРМУЛА ---
            # Мы должны скроллить не на процент от ВСЕЙ высоты,
            # а на процент от ДОСТУПНОГО для скролла расстояния.
            # Доступное = Полная высота - Высота окна просмотра.
            
            js = f"""
                // Надежный способ получить высоту всего документа в разных браузерах
                var body = document.body;
                var html = document.documentElement;
                
                var totalHeight = Math.max( body.scrollHeight, body.offsetHeight, 
                                            html.clientHeight, html.scrollHeight, html.offsetHeight );
                                       
                // Высота видимой области (viewport)
                var viewportHeight = window.innerHeight;
                
                // Максимально возможная позиция скролла (низ страницы)
                var maxScrollY = totalHeight - viewportHeight;
                
                // Если контент меньше окна, скроллить не нужно
                if (maxScrollY < 0) {{
                    maxScrollY = 0;
                }}
                
                // Скроллим к нужной точке
                window.scrollTo(0, maxScrollY * {percent});
            """
            self.page().runJavaScript(js)