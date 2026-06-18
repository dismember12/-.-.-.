"""
DocGen AI — Генератор документації.

Головний модуль оркестрації: приймає файли → аналізує через CodeAnalyzer →
передає у LangChain Pipeline для генерації через LLM → повертає результат.

Якщо LLM (OpenAI) недоступний, використовує fallback на шаблони
для demo-режиму генерації документації без AI.
"""
from typing import Optional

from core.analyzer import CodeAnalyzer, FileAnalysis
from core.langchain_pipeline import LangChainPipeline
from config import Config


# ─────────────────────────────────────────────
# Шаблони для Demo-режиму (працюють без LLM)
# Використовуються коли OpenAI API ключ
# не налаштований або LLM недоступний
# ─────────────────────────────────────────────

DEMO_TEMPLATES = {
    # Шаблон для API Reference документації
    "api_reference": """# 📘 API Reference — Технічна документація

## Огляд проєкту

Цей документ містить повну автоматично згенеровану API Reference документацію.
Документація створена на основі статичного аналізу вихідного коду проєкту,
що включає {files_count} файл(ів) загальною кількістю {total_lines} рядків.

Основна мова проєкту: **{primary_language}**.

---

## 📊 Статистика проєкту

| Метрика | Значення |
|---------|----------|
| 📁 Кількість файлів | {files_count} |
| 📝 Рядків коду | {code_lines} |
| 💬 Рядків коментарів | {comment_lines} |
| 📐 Всього рядків | {total_lines} |
| 🏗️ Кількість класів | {classes_count} |
| ⚙️ Кількість функцій | {functions_count} |

---

## 📁 Файли проєкту

{file_list}

---

{classes_section}

---

{functions_section}

---

{variables_section}

---

## 📦 Залежності

{dependencies_section}

---

> 📌 *Документація згенерована автоматично DocGen AI (demo-режим без LLM).*
> *Підключіть OpenAI API ключ для ще більш детальної документації з поясненнями та прикладами коду.*
""",

    # Шаблон для README файлу
    "readme": """# 📦 {project_name}

## 📋 Опис

**{project_name}** — це програмний проєкт, написаний мовою **{primary_language}**.
Проєкт містить {files_count} файл(ів) загальною кількістю {total_lines} рядків коду,
з яких {code_lines} — рядки коду та {comment_lines} — коментарі.

Проєкт використовує мови програмування: {languages}.

---

## ✨ Особливості

- Проєкт містить **{classes_count}** клас(ів) та **{functions_count}** функцій
- Код добре структурований з розділенням на модулі
- Підтримка різних компонентів через класову архітектуру

---

## 📁 Структура проєкту

{file_list}

---

## 🏗️ Компоненти

{classes_section}

{functions_section}

---

## 🚀 Встановлення

### Передумови

- Python 3.10 або новіший
- pip (менеджер пакетів Python)

### Кроки встановлення

```bash
# 1. Клонувати репозиторій
git clone <url>
cd {project_name}

# 2. Створити віртуальне середовище (рекомендовано)
python -m venv venv
source venv/bin/activate   # Linux/macOS
venv\\Scripts\\activate      # Windows

# 3. Встановити залежності
pip install -r requirements.txt
```

---

## 📖 Використання

```python
# Імпортувати основні модулі
{import_examples}
```

---

## 📦 Залежності

{dependencies_section}

---

## 📄 Ліцензія

MIT License — вільне використання, модифікація та розповсюдження.

---

> 📌 *README згенеровано автоматично DocGen AI (demo-режим без LLM).*
> *Підключіть OpenAI API ключ для більш детальної генерації.*
""",

    # Шаблон для архітектурного огляду
    "architecture": """# 🏗️ Архітектурний огляд

## 📋 Загальна інформація

Цей документ описує архітектуру та структуру проєкту на основі
автоматичного аналізу вихідного коду.

Проєкт складається з **{files_count}** файлів, написаних мовами: **{languages}**.
Загальний обсяг — **{total_lines}** рядків, з яких **{code_lines}** — код
та **{comment_lines}** — коментарі.

---

## 🧩 Компоненти системи

Нижче наведено основні компоненти системи — класи, які формують
архітектуру проєкту та визначають його структуру.

{classes_section}

---

## ⚙️ Функціональний шар

Функції верхнього рівня, які забезпечують основну логіку додатку.

{functions_section}

---

## 📦 Залежності та імпорти

Проєкт використовує наступні зовнішні та внутрішні залежності:

{dependencies_section}

---

## 📁 Структура файлів

{file_list}

---

## 📊 Статистика коду

| Метрика | Значення | Опис |
|---------|----------|------|
| 📁 Файлів | {files_count} | Загальна кількість файлів у проєкті |
| 📝 Рядків коду | {code_lines} | Рядки з виконуваним кодом |
| 💬 Коментарів | {comment_lines} | Рядки з коментарями та документацією |
| 📐 Всього | {total_lines} | Загальна кількість рядків |
| 🏗️ Класів | {classes_count} | Кількість визначених класів |
| ⚙️ Функцій | {functions_count} | Кількість функцій верхнього рівня |
| 📊 Покриття коментарями | {comment_ratio}% | Відсоток коментарів до коду |

---

## 🔀 Потік даних

Загальний потік даних у системі:

1. **Вхідні дані** → Файли вихідного коду завантажуються у систему
2. **Аналіз** → Код аналізується на предмет структури (класи, функції, імпорти)
3. **Обробка** → Результати аналізу обробляються та форматуються
4. **Вихід** → Згенерована документація у вибраному форматі

---

> 📌 *Архітектурний огляд згенеровано автоматично DocGen AI (demo-режим без LLM).*
""",

    # Шаблон для посібника користувача
    "user_guide": """# 📖 Посібник користувача

## 👋 Вступ

Ласкаво просимо! Цей посібник детально описує роботу з проєктом
та допоможе вам швидко розпочати його використання.

Проєкт написано мовою **{primary_language}** і містить
**{files_count}** файлів загальним обсягом **{total_lines}** рядків коду.

---

## 🚀 Початок роботи

### Системні вимоги

- **Python** 3.10 або новіший
- **pip** — менеджер пакетів Python
- **Операційна система**: Windows 10+, macOS 12+, або Linux
{requirements_section}

### Встановлення

Виконайте наступні кроки для встановлення проєкту:

1. **Завантажте проєкт** з репозиторію або архіву
2. **Відкрийте термінал** у папці проєкту
3. **Створіть віртуальне середовище** (рекомендовано):
   ```bash
   python -m venv venv
   venv\\Scripts\\activate  # Windows
   ```
4. **Встановіть залежності**:
   ```bash
   pip install -r requirements.txt
   ```
5. **Запустіть програму**:
   ```bash
   python app.py
   ```

---

## ⚙️ Основні функції

Проєкт надає наступні функції для роботи:

{functions_section}

---

## 🏗️ Класи та компоненти

Основні компоненти системи, з якими ви можете взаємодіяти:

{classes_section}

---

## 📁 Файли проєкту

{file_list}

---

## ❓ FAQ — Поширені запитання

**Q: Які мови програмування підтримуються?**
A: Проєкт написано мовою **{primary_language}**. Використовувані мови: {languages}.

**Q: Які версії Python підтримуються?**
A: Рекомендується Python 3.10 або новіший.

**Q: Як повідомити про помилку?**
A: Створіть Issue у репозиторії проєкту з детальним описом проблеми.

**Q: Як внести зміни у проєкт?**
A: Створіть Fork репозиторію, внесіть зміни та відправте Pull Request.

---

## 🔧 Усунення несправностей

| Проблема | Рішення |
|----------|---------|
| `ModuleNotFoundError` | Встановіть залежності: `pip install -r requirements.txt` |
| Програма не запускається | Перевірте версію Python: `python --version` |
| Помилка кодування | Переконайтесь, що файли збережені у кодуванні UTF-8 |

---

> 📌 *Посібник згенеровано автоматично DocGen AI (demo-режим без LLM).*
> *Підключіть OpenAI API ключ для ще більш детальної генерації.*
""",
}


# ─────────────────────────────────────────────
# Головний клас генератора документації
# ─────────────────────────────────────────────

class DocGenerator:
    """
    Генератор технічної документації.

    Об'єднує CodeAnalyzer для аналізу коду та LangChainPipeline
    для генерації документації через LLM. Має вбудований кеш
    та fallback на шаблони у demo-режимі.
    """

    def __init__(self, api_key: str = "", model: str = "gpt-4o-mini",
                 temperature: float = 0.3, max_tokens: int = 4096):
        """
        Ініціалізація генератора документації.

        Args:
            api_key: OpenAI API ключ (порожній = demo-режим)
            model: Назва моделі LLM
            temperature: Температура генерації
            max_tokens: Максимальна кількість токенів
        """
        self.analyzer = CodeAnalyzer()         # Аналізатор вихідного коду
        self.pipeline = LangChainPipeline(     # LangChain pipeline для LLM
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        self._cache: dict[str, str] = {}       # Кеш результатів генерації

    def update_settings(self, api_key: str = "", model: str = "",
                        temperature: Optional[float] = None,
                        max_tokens: Optional[int] = None):
        """
        Оновити налаштування LLM pipeline.

        Після зміни налаштувань скидає кешований екземпляр LLM
        та очищує кеш результатів.

        Args:
            api_key: Новий API ключ (порожній = не змінювати)
            model: Нова модель (порожня = не змінювати)
            temperature: Нова температура (None = не змінювати)
            max_tokens: Нові макс. токени (None = не змінювати)
        """
        if api_key:
            self.pipeline.api_key = api_key
            self.pipeline._llm = None   # Скинути кешований LLM екземпляр
        if model:
            self.pipeline.model = model
            self.pipeline._llm = None
        if temperature is not None:
            self.pipeline.temperature = temperature
            self.pipeline._llm = None
        if max_tokens is not None:
            self.pipeline.max_tokens = max_tokens
            self.pipeline._llm = None

        # Очистити кеш, бо налаштування змінилися
        self._cache.clear()

    def generate(self, files: list[tuple[str, str]], doc_type: str,
                 language: str = "uk") -> str:
        """
        Згенерувати документацію для набору файлів.

        Послідовність: аналіз файлів → форматування → LLM генерація.
        Якщо LLM недоступний — використовує шаблони (demo-режим).

        Args:
            files: Список кортежів (filename, content)
            doc_type: Тип документації (api_reference, readme, тощо)
            language: Мова документації (uk або en)

        Returns:
            Згенерована документація у Markdown форматі
        """
        # Створити ключ кешу для уникнення повторної генерації
        cache_key = f"{doc_type}:{language}:" + ":".join(f[0] for f in files)
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Крок 1: Аналізувати всі файли через CodeAnalyzer
        analyses = self.analyzer.analyze_multiple_files(files)

        # Крок 2: Форматувати результати аналізу для передачі в LLM
        analysis_text = "\n\n---\n\n".join(
            self.analyzer.format_analysis_for_llm(a) for a in analyses
        )

        # Крок 3: Зібрати весь вихідний код в один текст
        source_code = "\n\n".join(
            f"# === {a.filename} ===\n{a.raw_content}" for a in analyses
        )

        # Крок 4: Спробувати LLM, при помилці — fallback на шаблони
        if self.pipeline.is_available():
            try:
                # Генерація через LLM (OpenAI)
                result = self.pipeline.generate(
                    doc_type=doc_type,
                    code_analysis=analysis_text,
                    source_code=source_code,
                    language=language,
                )
            except Exception as e:
                # Помилка LLM — використати шаблони
                result = self._generate_from_template(analyses, doc_type)
                result += f"\n\n> ⚠️ *LLM помилка: {str(e)}. Використано шаблонну генерацію.*"
        else:
            # LLM недоступний — використати шаблони (demo-режим)
            result = self._generate_from_template(analyses, doc_type)

        # Зберегти результат у кеш
        self._cache[cache_key] = result
        return result

    # ─── Генерація з шаблонів (Demo-режим) ───

    def _generate_from_template(self, analyses: list[FileAnalysis],
                                doc_type: str) -> str:
        """
        Генерація документації з шаблонів (demo-режим без LLM).

        Збирає дані з результатів аналізу та підставляє їх у шаблон.

        Args:
            analyses: Список результатів аналізу файлів
            doc_type: Тип документації

        Returns:
            Документація, згенерована з шаблону
        """
        template = DEMO_TEMPLATES.get(doc_type, DEMO_TEMPLATES["api_reference"])

        # Зібрати всі дані з усіх аналізів
        all_classes = []
        all_functions = []
        all_imports = []
        all_variables = []
        languages = set()
        total_code_lines = 0
        total_comment_lines = 0
        total_lines = 0

        for analysis in analyses:
            all_classes.extend(analysis.classes)
            all_functions.extend(analysis.functions)
            all_imports.extend(analysis.imports)
            all_variables.extend(analysis.global_variables)
            languages.add(analysis.language)
            total_code_lines += analysis.code_lines
            total_comment_lines += analysis.comment_lines
            total_lines += analysis.total_lines

        # Форматувати окремі секції документації
        classes_section = self._format_classes_section(all_classes)
        functions_section = self._format_functions_section(all_functions)
        variables_section = self._format_variables_section(all_variables)
        file_list = self._format_file_list(analyses)
        dependencies_section = self._format_dependencies(all_imports)
        import_examples = self._format_import_examples(analyses)

        # Визначити назву проєкту з першого файлу
        project_name = analyses[0].filename.split("/")[0] if analyses else "Project"
        if "." in project_name:
            project_name = project_name.rsplit(".", 1)[0]

        # Визначити основну мову програмування
        primary_language = max(languages, key=lambda x: x) if languages else "python"

        # Обчислити відсоток покриття коментарями
        comment_ratio = round(
            (total_comment_lines / total_code_lines * 100) if total_code_lines > 0 else 0, 1
        )

        # Підставити дані у шаблон
        return template.format(
            project_name=project_name,
            files_count=len(analyses),
            total_lines=total_lines,
            code_lines=total_code_lines,
            comment_lines=total_comment_lines,
            comment_ratio=comment_ratio,
            classes_count=len(all_classes),
            functions_count=len(all_functions),
            languages=", ".join(sorted(languages)),
            primary_language=primary_language,
            classes_section=classes_section or "*Класи не знайдено в проєкті.*",
            functions_section=functions_section or "*Функції верхнього рівня не знайдено.*",
            variables_section=variables_section or "",
            file_list=file_list,
            dependencies_section=dependencies_section or "*Зовнішні залежності не знайдено.*",
            import_examples=import_examples,
            requirements_section="",
        )

    # ─── Форматування секцій документації ───

    def _format_classes_section(self, classes) -> str:
        """Форматувати секцію з детальним описом класів для документації."""
        if not classes:
            return ""
        parts = ["## 🏗️ Класи\n"]
        parts.append(f"Проєкт містить **{len(classes)}** клас(ів):\n")

        for i, cls in enumerate(classes, 1):
            bases = f"({', '.join(cls.bases)})" if cls.bases else ""
            parts.append(f"### {i}. `class {cls.name}{bases}`")
            parts.append(f"\n📍 Визначений у рядку **{cls.line_number}**")

            if bases:
                parts.append(f"\n🔗 Наслідує від: {', '.join(f'`{b}`' for b in cls.bases)}")

            if cls.docstring:
                parts.append(f"\n> {cls.docstring}\n")
            else:
                parts.append(f"\n*Клас `{cls.name}` — компонент системи.*\n")

            if cls.decorators:
                parts.append("**Декоратори:**")
                for dec in cls.decorators:
                    parts.append(f"- `@{dec}`")
                parts.append("")

            if cls.methods:
                method_count = len(cls.methods)
                public_methods = [m for m in cls.methods if not m.name.startswith("_")]
                private_methods = [m for m in cls.methods if m.name.startswith("_") and not m.name.startswith("__")]
                dunder_methods = [m for m in cls.methods if m.name.startswith("__")]

                parts.append(f"**Методи** ({method_count} загалом: "
                             f"{len(public_methods)} публічних, "
                             f"{len(private_methods)} приватних, "
                             f"{len(dunder_methods)} спеціальних):\n")

                parts.append("| # | Метод | Параметри | Повертає | Опис |")
                parts.append("|---|-------|-----------|---------|------|")
                for j, m in enumerate(cls.methods, 1):
                    args = ", ".join(a for a in m.args if a != "self")
                    ret = m.return_type or "—"
                    prefix = "🔄 " if m.is_async else ""
                    # Скоротити docstring до першого речення
                    desc = ""
                    if m.docstring:
                        desc = m.docstring.split("\n")[0].strip()[:60]
                    elif m.name == "__init__":
                        desc = "Конструктор класу"
                    elif m.name.startswith("_"):
                        desc = "Внутрішній метод"
                    else:
                        desc = "—"
                    parts.append(f"| {j} | {prefix}`{m.name}` | `{args or '—'}` | `{ret}` | {desc} |")
            else:
                parts.append("*Клас не містить методів.*")

            parts.append("\n---\n")

        return "\n".join(parts)

    def _format_functions_section(self, functions) -> str:
        """Форматувати секцію з детальним описом функцій для документації."""
        if not functions:
            return ""

        # Відфільтрувати тільки функції верхнього рівня
        top_level = [f for f in functions if not f.is_method]
        if not top_level:
            return ""

        parts = ["## ⚙️ Функції\n"]
        parts.append(f"Проєкт містить **{len(top_level)}** функцій верхнього рівня:\n")

        parts.append("| # | Функція | Параметри | Повертає | Рядок | Опис |")
        parts.append("|---|---------|-----------|---------|-------|------|")
        for i, func in enumerate(top_level, 1):
            args = ", ".join(func.args)
            ret = func.return_type or "—"
            prefix = "🔄 " if func.is_async else ""
            desc = ""
            if func.docstring:
                desc = func.docstring.split("\n")[0].strip()[:50]
            else:
                desc = "—"
            parts.append(f"| {i} | {prefix}`{func.name}` | `{args or '—'}` | `{ret}` | {func.line_number} | {desc} |")

        # Додаткові деталі для кожної функції
        parts.append("\n### Деталі функцій\n")
        for func in top_level:
            if func.is_method:
                continue
            prefix = "🔄 " if func.is_async else ""
            parts.append(f"#### {prefix}`{func.name}()`")
            parts.append(f"\n📍 Рядок **{func.line_number}**")

            if func.decorators:
                parts.append(f"\n🏷️ Декоратори: {', '.join(f'`@{d}`' for d in func.decorators)}")

            if func.docstring:
                parts.append(f"\n> {func.docstring}\n")

            if func.args:
                parts.append("**Параметри:**")
                for arg in func.args:
                    parts.append(f"- `{arg}`")
                parts.append("")

            if func.return_type:
                parts.append(f"**Повертає:** `{func.return_type}`\n")

            parts.append("")

        return "\n".join(parts)

    def _format_variables_section(self, variables) -> str:
        """Форматувати секцію з описом глобальних змінних."""
        if not variables:
            return ""
        parts = ["## 📌 Глобальні змінні та константи\n"]
        parts.append(f"Знайдено **{len(variables)}** глобальних змінних:\n")
        for var in variables:
            parts.append(f"- `{var}` — глобальна змінна/константа")
        return "\n".join(parts)

    def _format_file_list(self, analyses) -> str:
        """Форматувати список файлів проєкту з детальною статистикою."""
        icons = {"python": "🐍", "javascript": "📜", "typescript": "🔷",
                 "java": "☕", "csharp": "🟣", "go": "🔵", "rust": "🦀",
                 "ruby": "💎", "php": "🐘", "cpp": "⚙️", "c": "⚙️"}

        parts = ["| # | Файл | Мова | Рядків | Коду | Коментарів |"]
        parts.append("|---|------|------|--------|------|------------|")
        for i, a in enumerate(analyses, 1):
            icon = icons.get(a.language, "📄")
            parts.append(
                f"| {i} | {icon} `{a.filename}` | {a.language} | "
                f"{a.total_lines} | {a.code_lines} | {a.comment_lines} |"
            )
        return "\n".join(parts)

    def _format_dependencies(self, imports) -> str:
        """Форматувати список залежностей з розділенням на стандартні та зовнішні."""
        if not imports:
            return ""

        # Стандартні модулі Python
        stdlib = {"os", "sys", "re", "json", "math", "datetime", "typing",
                  "collections", "functools", "itertools", "pathlib", "abc",
                  "dataclasses", "enum", "io", "hashlib", "uuid", "copy",
                  "ast", "inspect", "argparse", "logging", "unittest", "time"}

        std_mods = set()
        ext_mods = set()
        for imp in imports:
            mod = imp.module.split(".")[0]
            if mod:
                if mod in stdlib:
                    std_mods.add(mod)
                else:
                    ext_mods.add(mod)

        parts = []
        if std_mods:
            parts.append("**Стандартна бібліотека Python:**")
            for mod in sorted(std_mods):
                parts.append(f"- `{mod}`")
            parts.append("")

        if ext_mods:
            parts.append("**Зовнішні залежності:**")
            for mod in sorted(ext_mods):
                parts.append(f"- `{mod}`")
            parts.append("")

        if not parts:
            parts.append("*Залежності не знайдено.*")

        return "\n".join(parts)

    def _format_import_examples(self, analyses) -> str:
        """Створити приклади імпорту для Python модулів з класами та функціями."""
        parts = []
        for a in analyses:
            if a.language == "python":
                module = a.filename.replace(".py", "").replace("/", ".")
                if a.classes:
                    names = ", ".join(c.name for c in a.classes[:3])
                    parts.append(f"from {module} import {names}")
                elif a.functions:
                    top_funcs = [f for f in a.functions if not f.is_method][:3]
                    if top_funcs:
                        names = ", ".join(f.name for f in top_funcs)
                        parts.append(f"from {module} import {names}")
        if not parts:
            parts.append("# Імпортуйте необхідні модулі")
        return "\n".join(parts)

