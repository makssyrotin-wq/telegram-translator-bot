from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from languages import LANG_ORDER, LANGUAGES, lang_callback_data


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Перевести фразу", callback_data="menu:translate"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📜 История переводов", callback_data="menu:history"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🌍 Сменить язык перевода", callback_data="menu:lang"
                )
            ],
        ]
    )


def language_keyboard() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for key in LANG_ORDER:
        flag, name = LANGUAGES[key]
        text = f"{flag} {name}"
        row.append(
            InlineKeyboardButton(text=text, callback_data=lang_callback_data(key))
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def after_translation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔄 Перевести еще раз", callback_data="after:again"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🌍 Сменить язык", callback_data="after:lang"
                )
            ],
            [InlineKeyboardButton(text="📜 История", callback_data="after:history")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="after:home")],
        ]
    )