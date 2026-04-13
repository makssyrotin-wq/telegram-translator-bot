import logging

from aiogram import F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import database as db
from keyboards import (
    after_translation_keyboard,
    language_keyboard,
    main_menu_keyboard,
)
from languages import (
    DEFAULT_LANG_KEY,
    LANG_KEY_TO_GPT_NAME,
    LANGUAGES,
    is_valid_lang_key,
    parse_lang_callback,
)
from openrouter_client import OpenRouterError, translate_text
from states import TranslateStates

logger = logging.getLogger(__name__)
router = Router(name="main")


def _translation_lang_key(user_id: int) -> str | None:
    """
    None — в БД недопустимое значение языка, нужно выбрать из списка.
    Если записи нет — English по умолчанию.
    """
    raw = db.get_last_lang(user_id)
    if raw is None:
        return DEFAULT_LANG_KEY
    if is_valid_lang_key(raw):
        return raw
    return None


def _current_lang_display(user_id: int) -> str:
    raw = db.get_last_lang(user_id)
    if raw is None:
        _, label = LANGUAGES[DEFAULT_LANG_KEY]
        return label
    if is_valid_lang_key(raw):
        _, label = LANGUAGES[raw]
        return label
    _, def_label = LANGUAGES[DEFAULT_LANG_KEY]
    return f"{def_label} (ошибка сохранения — выбери язык заново)"


async def _send_main_menu(message: Message, user_id: int) -> None:
    lang = _current_lang_display(user_id)
    await message.answer(
        f"Привет! Я бот-переводчик. Твой текущий язык: {lang}.\nВыбери действие:",
        reply_markup=main_menu_keyboard(),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not message.from_user:
        return
    await _send_main_menu(message, message.from_user.id)


def _invalid_lang_notice() -> str:
    return (
        "Не удалось определить язык перевода из сохранённых настроек. "
        "Выбери язык из списка:"
    )


@router.callback_query(F.data == "menu:home")
@router.callback_query(F.data == "after:home")
async def cb_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if not callback.message or not callback.from_user:
        await callback.answer()
        return
    lang = _current_lang_display(callback.from_user.id)
    await callback.message.answer(
        f"Главное меню. Текущий язык перевода: {lang}.",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:translate")
@router.callback_query(F.data == "after:again")
async def cb_start_translate(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user:
        await callback.answer()
        return
    if _translation_lang_key(callback.from_user.id) is None:
        await callback.message.answer(
            _invalid_lang_notice(),
            reply_markup=language_keyboard(),
        )
        await callback.answer()
        return
    await state.set_state(TranslateStates.waiting_for_text)
    await callback.message.answer(
        "Напиши текст для перевода (не более 1000 символов)",
    )
    await callback.answer()


@router.callback_query(F.data == "menu:lang")
@router.callback_query(F.data == "after:lang")
async def cb_open_languages(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer()
        return
    await callback.message.answer(
        "Выбери язык перевода:",
        reply_markup=language_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def cb_pick_language(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user:
        await callback.answer()
        return
    key = parse_lang_callback(callback.data)
    if not is_valid_lang_key(key):
        await callback.message.answer(
            "Такой язык недоступен. Выбери один из списка:",
            reply_markup=language_keyboard(),
        )
        await callback.answer()
        return
    db.set_last_lang(callback.from_user.id, key)
    flag, name = LANGUAGES[key]
    await state.clear()
    await callback.message.answer(
        f"Язык перевода сохранён: {flag} {name}.",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:history")
@router.callback_query(F.data == "after:history")
async def cb_history(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user:
        await callback.answer()
        return
    items = db.get_history(callback.from_user.id, limit=3)
    if not items:
        await callback.message.answer(
            "📜 Пока нет сохранённых переводов.",
            reply_markup=main_menu_keyboard(),
        )
    else:
        lines = ["📜 Твои последние 3 перевода:\n"]
        for i, (orig, lang, trans, ts) in enumerate(items, start=1):
            lines.append(f"{i}. {orig}\n   → {lang} → {trans}\n   🕐 {ts}\n")
        await callback.message.answer(
            "\n".join(lines).strip(),
            reply_markup=main_menu_keyboard(),
        )
    await state.clear()
    await callback.answer()


@router.message(StateFilter(TranslateStates.waiting_for_text), F.text)
async def on_text_for_translation(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.text is None:
        return
    text = message.text.strip()
    if len(text) > 1000:
        await message.answer(
            "Слишком длинный текст, сократи до 1000 символов",
        )
        return

    lang_key = _translation_lang_key(message.from_user.id)
    if lang_key is None:
        await state.clear()
        await message.answer(
            _invalid_lang_notice(),
            reply_markup=language_keyboard(),
        )
        return

    gpt_lang = LANG_KEY_TO_GPT_NAME[lang_key]
    _, label = LANGUAGES[lang_key]

    try:
        translated = await translate_text(text, gpt_lang)
    except OpenRouterError:
        logger.warning("OpenRouter translation failed for user %s", message.from_user.id)
        await state.clear()
        await message.answer(
            "Ошибка перевода, попробуй позже",
            reply_markup=main_menu_keyboard(),
        )
        return

    db.add_translation(
        message.from_user.id,
        text,
        label,
        translated,
    )
    await state.clear()
    await message.answer(
        "✅ Перевод готов:\n\n"
        f"📝 Исходный текст: {text}\n"
        f"🎯 Перевод (на {label}): {translated}",
        reply_markup=after_translation_keyboard(),
    )


@router.message(StateFilter(TranslateStates.waiting_for_text))
async def on_non_text_while_waiting(message: Message) -> None:
    await message.answer(
        "Пришли текстовое сообщение для перевода (до 1000 символов).",
    )


@router.message()
async def fallback_messages(message: Message, state: FSMContext) -> None:
    """Вне сценария перевода — подсказка использовать кнопки."""
    current = await state.get_state()
    if current == TranslateStates.waiting_for_text.state:
        return
    await message.answer(
        "Используй кнопки меню или команду /start.",
        reply_markup=main_menu_keyboard(),
    )


@router.callback_query()
async def cb_unknown(callback: CallbackQuery) -> None:
    await callback.answer("Действие устарело, нажми /start", show_alert=False)
