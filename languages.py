# Ключи хранятся в БД (как в задании: English, Russian, ...)
LANGUAGES: dict[str, tuple[str, str]] = {
    "English": ("🇬🇧", "English"),
    "Russian": ("🇷🇺", "Русский"),
    "Spanish": ("🇪🇸", "Spanish"),
    "German": ("🇩🇪", "German"),
    "French": ("🇫🇷", "French"),
    "Chinese": ("🇨🇳", "Chinese"),
}

LANG_ORDER = ["English", "Russian", "Spanish", "German", "French", "Chinese"]

DEFAULT_LANG_KEY = "English"

# Имя языка для промпта GPT (на английском)
LANG_KEY_TO_GPT_NAME: dict[str, str] = {
    "English": "English",
    "Russian": "Russian",
    "Spanish": "Spanish",
    "German": "German",
    "French": "French",
    "Chinese": "Chinese",
}


def lang_callback_data(key: str) -> str:
    return f"lang:{key}"


def parse_lang_callback(data: str) -> str | None:
    if not data.startswith("lang:"):
        return None
    key = data.split(":", 1)[1]
    return key if key in LANGUAGES else None


def is_valid_lang_key(key: str | None) -> bool:
    return key is not None and key in LANGUAGES
