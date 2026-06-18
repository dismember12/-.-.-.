"""
DocGen AI — Експортери документації.

Модуль для експорту згенерованої документації у різні формати:
- Markdown (.md) — з YAML front matter метаданими
- HTML (.html) — стилізований HTML з темною темою, підсвіткою коду
  та красивим оформленням
"""
import markdown
import re
from datetime import datetime


class MarkdownExporter:
    """
    Експорт документації у Markdown формат.

    Додає YAML front matter з метаданими (заголовок, автор, дата)
    на початок Markdown документу.
    """

    @staticmethod
    def export(content: str, title: str = "Documentation") -> str:
        """
        Повернути Markdown документ з YAML front matter метаданими.

        Args:
            content: Вміст документації у Markdown
            title: Заголовок документу

        Returns:
            Markdown з доданими метаданими на початку
        """
        # Сформувати YAML front matter блок
        header = f"""---
title: "{title}"
generated_by: "DocGen AI"
date: "{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
---

"""
        return header + content


class HTMLExporter:
    """
    Експорт документації у HTML з красивим оформленням.

    Конвертує Markdown у HTML та обгортає його у стилізований
    HTML шаблон з темною темою, шрифтами Google Fonts
    та підсвіткою коду через Highlight.js.
    """

    # HTML шаблон для експорту документації
    # Використовує CSS змінні для кольорів та стилів
    # Подвійні фігурні дужки {{ }} — екранування для Python .format()
    TEMPLATE = """<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} — DocGen AI</title>
    <!-- Шрифти Google Fonts: Inter для тексту, JetBrains Mono для коду -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <!-- Highlight.js для підсвітки синтаксису коду -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
    <style>
        /* CSS змінні для темної теми */
        :root {{
            --bg-primary: #0f0f17;
            --bg-secondary: #1a1a2e;
            --bg-card: #16213e;
            --text-primary: #e0e0e0;
            --text-secondary: #a0a0b8;
            --accent-primary: #7c3aed;
            --accent-secondary: #06b6d4;
            --border-color: rgba(124, 58, 237, 0.2);
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Inter', sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.8;
            padding: 2rem;
        }}
        /* Контейнер документації */
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: var(--bg-secondary);
            border-radius: 16px;
            padding: 3rem;
            border: 1px solid var(--border-color);
            box-shadow: 0 20px 60px rgba(0,0,0,0.4);
        }}
        /* Заголовки */
        h1 {{ 
            font-size: 2.2rem; 
            font-weight: 700;
            margin-bottom: 1.5rem;
            background: linear-gradient(135deg, #7c3aed, #06b6d4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        h2 {{ 
            font-size: 1.6rem; 
            font-weight: 600; 
            margin: 2rem 0 1rem;
            color: #c4b5fd;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.5rem;
        }}
        h3 {{ font-size: 1.2rem; font-weight: 600; margin: 1.5rem 0 0.8rem; color: #a5f3fc; }}
        h4 {{ font-size: 1rem; font-weight: 600; margin: 1rem 0 0.5rem; color: #e0e0e0; }}
        p {{ margin-bottom: 1rem; color: var(--text-secondary); }}
        a {{ color: var(--accent-secondary); text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        /* Інлайн код */
        code {{
            font-family: 'JetBrains Mono', monospace;
            background: rgba(124, 58, 237, 0.15);
            padding: 0.15em 0.4em;
            border-radius: 4px;
            font-size: 0.9em;
            color: #c4b5fd;
        }}
        /* Блоки коду */
        pre {{
            background: #0d1117 !important;
            border-radius: 12px;
            padding: 1.2rem;
            margin: 1rem 0;
            overflow-x: auto;
            border: 1px solid var(--border-color);
        }}
        pre code {{
            background: none;
            padding: 0;
            color: #e0e0e0;
        }}
        /* Таблиці */
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 1rem 0;
        }}
        th, td {{
            padding: 0.6rem 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        th {{ 
            background: rgba(124, 58, 237, 0.15);
            color: #c4b5fd;
            font-weight: 600;
        }}
        /* Списки */
        ul, ol {{ margin: 0.5rem 0 1rem 1.5rem; color: var(--text-secondary); }}
        li {{ margin-bottom: 0.3rem; }}
        /* Цитати */
        blockquote {{
            border-left: 3px solid var(--accent-primary);
            padding: 0.5rem 1rem;
            margin: 1rem 0;
            background: rgba(124, 58, 237, 0.08);
            border-radius: 0 8px 8px 0;
            color: var(--text-secondary);
        }}
        hr {{
            border: none;
            border-top: 1px solid var(--border-color);
            margin: 2rem 0;
        }}
        /* Футер */
        .footer {{
            text-align: center;
            margin-top: 3rem;
            padding-top: 1.5rem;
            border-top: 1px solid var(--border-color);
            color: var(--text-secondary);
            font-size: 0.85rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        {content}
        <div class="footer">
            <p>📄 Згенеровано <strong>DocGen AI</strong> — {date}</p>
        </div>
    </div>
    <!-- Ініціалізація підсвітки синтаксису для всіх блоків коду -->
    <script>hljs.highlightAll();</script>
</body>
</html>"""

    @staticmethod
    def export(md_content: str, title: str = "Documentation") -> str:
        """
        Конвертувати Markdown у стилізований HTML документ.

        Видаляє YAML front matter (якщо є), конвертує Markdown у HTML
        через бібліотеку markdown та вставляє у стилізований шаблон.

        Args:
            md_content: Вміст документації у Markdown
            title: Заголовок документу

        Returns:
            Повний HTML документ з оформленням
        """
        # Видалити YAML front matter блок (--- ... ---) якщо він є
        md_clean = re.sub(r'^---\n.*?\n---\n', '', md_content, flags=re.DOTALL)

        # Конвертувати Markdown → HTML з розширеннями
        extensions = [
            "markdown.extensions.fenced_code",   # Блоки коду з ```
            "markdown.extensions.tables",         # Таблиці
            "markdown.extensions.toc",            # Зміст
            "markdown.extensions.nl2br",          # Нові рядки → <br>
        ]
        html_content = markdown.markdown(md_clean, extensions=extensions)

        # Вставити HTML у шаблон з поточною датою
        return HTMLExporter.TEMPLATE.format(
            title=title,
            content=html_content,
            date=datetime.now().strftime("%d.%m.%Y %H:%M"),
        )
