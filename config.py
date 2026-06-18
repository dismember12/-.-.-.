"""
DocGen AI — Конфігурація додатку.

Центральний файл конфігурації для десктопного додатку.
Містить шляхи, дозволені розширення файлів, налаштування LLM
та типи документації.
"""
import os
from dotenv import load_dotenv

# Завантажити змінні середовища з файлу .env (якщо він є)
load_dotenv()


class Config:
    """
    Основна конфігурація додатку.

    Всі налаштування можна перевизначити через змінні середовища
    або файл .env у кореневій папці проєкту.
    """

    # ─── Шляхи та файлова система ───

    # Папка для тимчасового зберігання завантажених файлів
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")

    # Папка для збереження згенерованої документації
    OUTPUT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

    # Дозволені розширення файлів для аналізу
    ALLOWED_EXTENSIONS = {
        # Мови програмування
        "py", "js", "ts", "jsx", "tsx", "java", "cs", "cpp", "c", "h",
        "go", "rs", "rb", "php", "swift", "kt", "scala", "sql",
        # Розмітка та конфігурації
        "html", "css", "json", "yaml", "yml", "toml", "xml", "md", "txt"
    }

    # ─── Налаштування LLM (OpenAI) ───

    # API ключ OpenAI (порожній = demo-режим без AI)
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

    # Модель LLM для генерації документації
    LLM_MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    # Температура генерації: 0.0 = детерміновано, 1.0 = максимально креативно
    LLM_TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.3"))

    # Максимальна кількість токенів у відповіді LLM
    LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "4096"))

    # ─── Налаштування документації ───

    # Мова документації за замовчуванням (uk = українська, en = англійська)
    DEFAULT_LANGUAGE = "uk"

    # Доступні типи документації з їх мітками
    DOC_TYPES = {
        "api_reference": "API Reference",
        "readme": "README",
        "architecture": "Архітектурний огляд",
        "user_guide": "Посібник користувача",
    }

    @staticmethod
    def ensure_dirs():
        """Створити необхідні директорії якщо вони не існують."""
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.OUTPUT_FOLDER, exist_ok=True)
