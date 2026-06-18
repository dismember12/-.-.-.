"""
DocGen AI — LangChain Pipeline.

Модуль для інтеграції з OpenAI LLM через LangChain.
Містить налаштування prompt templates для різних типів
документації та chain для генерації тексту.

Підтримувані типи документації:
- API Reference — технічна документація API
- README — файл README для проєкту
- Architecture — архітектурний огляд системи
- User Guide — посібник користувача
"""
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


# ─────────────────────────────────────────────
# Prompt Templates — шаблони промптів для LLM
# Кожен шаблон містить системний промпт (роль AI)
# та користувацький промпт (дані для обробки)
# ─────────────────────────────────────────────

# Промпт для генерації API Reference документації
API_REFERENCE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Ти — експерт з технічної документації. Створи детальну API Reference документацію 
на основі аналізу коду. Документація повинна бути {language_label}.

Формат документації:
- Заголовок модуля з описом
- Для кожного класу: опис, атрибути, методи з параметрами та типами повернення
- Для кожної функції: опис, параметри, тип повернення, приклади використання
- Використовуй Markdown форматування
- Додай приклади коду де можливо
- Будь точним та детальним"""),
    ("human", """Ось результат аналізу коду:

{code_analysis}

Ось вихідний код:

```
{source_code}
```

Створи повну API Reference документацію."""),
])

# Промпт для генерації README файлу
README_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Ти — експерт з технічної документації. Створи професійний README.md файл 
на основі аналізу коду проєкту. Документація повинна бути {language_label}.

Структура README:
1. Назва проєкту та короткий опис
2. Особливості (Features)
3. Вимоги (Requirements)
4. Встановлення (Installation)
5. Використання (Usage) з прикладами коду
6. Структура проєкту
7. API огляд (якщо є)
8. Ліцензія

Використовуй Markdown з бейджами, таблицями та красивим форматуванням."""),
    ("human", """Ось результат аналізу файлів проєкту:

{code_analysis}

Ось вихідний код:

```
{source_code}
```

Створи професійний README.md."""),
])

# Промпт для генерації архітектурного огляду
ARCHITECTURE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Ти — системний архітектор. Створи документ з описом архітектури проєкту 
на основі аналізу коду. Документація повинна бути {language_label}.

Структура документа:
1. Огляд системи
2. Архітектурні рішення
3. Компоненти системи та їх взаємодія
4. Діаграма залежностей (описати текстово у форматі Mermaid)
5. Потік даних
6. Патерни проєктування, що використовуються
7. Масштабування та розширення

Використовуй Markdown з Mermaid діаграмами."""),
    ("human", """Ось результат аналізу файлів проєкту:

{code_analysis}

Ось вихідний код:

```
{source_code}
```

Створи документ з описом архітектури."""),
])

# Промпт для генерації посібника користувача
USER_GUIDE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """Ти — технічний письменник. Створи посібник користувача 
на основі аналізу коду. Документація повинна бути {language_label}.

Структура посібника:
1. Вступ — що робить програма
2. Початок роботи (Getting Started)
3. Основні функції — покрокові інструкції
4. Приклади використання
5. Поширені запитання (FAQ)
6. Усунення несправностей (Troubleshooting)

Пиши простою зрозумілою мовою. Додавай приклади та пояснення."""),
    ("human", """Ось результат аналізу коду:

{code_analysis}

Ось вихідний код:

```
{source_code}
```

Створи посібник користувача."""),
])

# Словник усіх промптів для швидкого доступу за типом документації
PROMPTS = {
    "api_reference": API_REFERENCE_PROMPT,
    "readme": README_PROMPT,
    "architecture": ARCHITECTURE_PROMPT,
    "user_guide": USER_GUIDE_PROMPT,
}

# Мітки мов для вставки у промпти (визначає мову відповіді LLM)
LANGUAGE_LABELS = {
    "uk": "українською мовою",
    "en": "in English",
}


class LangChainPipeline:
    """
    LangChain pipeline для генерації технічної документації.

    Використовує OpenAI ChatGPT моделі для генерації
    документації на основі аналізу вихідного коду.
    Підтримує різні типи документації та мови.
    """

    def __init__(self, api_key: str, model: str = "gpt-4o-mini",
                 temperature: float = 0.3, max_tokens: int = 4096):
        """
        Ініціалізація LangChain pipeline.

        Args:
            api_key: OpenAI API ключ для автентифікації
            model: Назва моделі LLM (наприклад, "gpt-4o-mini", "gpt-4o")
            temperature: Температура генерації (0.0 — детерміновано, 1.0 — креативно)
            max_tokens: Максимальна кількість токенів у відповіді
        """
        self.api_key = api_key          # API ключ OpenAI
        self.model = model              # Назва моделі
        self.temperature = temperature  # Температура генерації
        self.max_tokens = max_tokens    # Ліміт токенів
        self._llm = None                # Кешований екземпляр LLM (lazy init)
        self._parser = StrOutputParser()  # Парсер для конвертації відповіді у рядок

    @property
    def llm(self):
        """
        Lazy initialization (відкладена ініціалізація) LLM.

        Створює екземпляр ChatOpenAI лише при першому зверненні,
        щоб не витрачати ресурси якщо LLM не потрібен.

        Returns:
            Екземпляр ChatOpenAI
        """
        if self._llm is None:
            self._llm = ChatOpenAI(
                api_key=self.api_key,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
        return self._llm

    def is_available(self) -> bool:
        """
        Перевірити чи доступний LLM (чи є API ключ).

        Returns:
            True якщо API ключ налаштований, False якщо ні
        """
        return bool(self.api_key and self.api_key.strip())

    def generate(self, doc_type: str, code_analysis: str,
                 source_code: str, language: str = "uk") -> str:
        """
        Згенерувати документацію заданого типу через LLM.

        Створює LangChain chain (prompt → LLM → parser) та
        виконує генерацію документації.

        Args:
            doc_type: Тип документації (api_reference, readme, architecture, user_guide)
            code_analysis: Форматований результат аналізу коду
            source_code: Оригінальний вихідний код
            language: Мова документації (uk — українська, en — англійська)

        Returns:
            Згенерована документація у Markdown форматі

        Raises:
            ValueError: Якщо API ключ не налаштований або невідомий тип документації
        """
        # Перевірити чи є API ключ
        if not self.is_available():
            raise ValueError("OpenAI API ключ не налаштований")

        # Обрати промпт за типом документації
        prompt = PROMPTS.get(doc_type)
        if not prompt:
            raise ValueError(f"Невідомий тип документації: {doc_type}")

        # Визначити мітку мови для промпту
        language_label = LANGUAGE_LABELS.get(language, LANGUAGE_LABELS["uk"])

        # Обмежити довжину вихідного коду щоб не перевищити ліміт контексту LLM
        max_code_len = 15000
        if len(source_code) > max_code_len:
            source_code = source_code[:max_code_len] + "\n\n... (код скорочено) ..."

        # Створити LangChain chain: prompt → LLM → parser
        chain = prompt | self.llm | self._parser

        # Виконати генерацію
        result = chain.invoke({
            "code_analysis": code_analysis,
            "source_code": source_code,
            "language_label": language_label,
        })

        return result
