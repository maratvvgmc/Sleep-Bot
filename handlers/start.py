import re
import logging

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from database import db
from keyboards import inline as kb
from keyboards.reply import main_menu_kb, BTN_WAKE_TIME
from utils import texts
from utils.validator import check_email
from utils.mailer import generate_code, send_verification_code

logger = logging.getLogger("start")
router = Router()

TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


class Registration(StatesGroup):
    waiting_email = State()
    waiting_code = State()
    waiting_custom_time = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user:
        await db.create_user(message.from_user.id, message.from_user.first_name or "друг")
        user = await db.get_user_by_tg_id(message.from_user.id)

    if user["email_verified"] and user["wake_time"]:
        await message.answer(
            "🌙 С возвращением в Царство MorpheuZ! Меню всегда под рукой 👇",
            reply_markup=main_menu_kb(),
        )
        return

    if user["email_verified"] and not user["wake_time"]:
        await message.answer(
            "✅ Почта уже подтверждена. Осталось выбрать время пробуждения ⏰",
            reply_markup=kb.wake_time_kb(),
        )
        return

    await message.answer(texts.WELCOME_TEXT)
    await state.set_state(Registration.waiting_email)


@router.message(Registration.waiting_email)
async def process_email(message: Message, state: FSMContext):
    is_valid, result = check_email(message.text or "")
    if not is_valid:
        await message.answer(
            f"❌ Похоже, это не рабочий email ({result}).\nПопробуй ввести ещё раз, например: name@gmail.com"
        )
        return

    email = result
    code = generate_code()
    await db.set_email_and_code(message.from_user.id, email, code)

    sent = await send_verification_code(email, code)
    if sent:
        await message.answer(f"📧 Я отправил код подтверждения на <b>{email}</b>. Введи его здесь:")
    else:
        # SMTP не настроен в .env — показываем код прямо в чате, чтобы не блокировать тестирование
         await message.answer(
                f"Твой код подтверждения: <b>{code}</b>\n\nОтправь его мне в чат, чтобы завершить регистрацию 🔑"
            )

    await state.set_state(Registration.waiting_code)


@router.message(Registration.waiting_code)
async def process_code(message: Message, state: FSMContext):
    user = await db.get_user_by_tg_id(message.from_user.id)
    entered = (message.text or "").strip()

    if not user or not user["verification_code"]:
        await message.answer("Что-то пошло не так, начни заново командой /start")
        await state.clear()
        return

    if entered != user["verification_code"]:
        await message.answer("❌ Код не совпадает. Проверь и введи ещё раз.")
        return

    await db.verify_email(message.from_user.id)
    await message.answer("✅ Почта подтверждена! Теперь укажи время пробуждения ⏰", reply_markup=kb.wake_time_kb())
    await state.clear()


@router.callback_query(F.data.startswith("wake:"))
async def process_wake_time(callback: CallbackQuery, state: FSMContext):
    value = callback.data.split(":", 1)[1]
    if value == "custom":
        await state.set_state(Registration.waiting_custom_time)
        await callback.message.answer("Напиши время в формате ЧЧ:ММ, например 07:15")
        await callback.answer()
        return

    await db.set_wake_time(callback.from_user.id, value)
    await callback.message.edit_text(f"✅ Готово! Буду будить тебя в {value}.")
    await callback.message.answer(
        "Меню всегда под рукой снизу экрана 👇",
        reply_markup=main_menu_kb(),
    )
    await callback.answer("Время сохранено 🌙")


@router.message(Registration.waiting_custom_time)
async def process_custom_time(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not TIME_RE.match(text):
        await message.answer("Хм, не похоже на время 🙈 Введи в формате ЧЧ:ММ, например 06:45")
        return
    await db.set_wake_time(message.from_user.id, text)
    await state.clear()
    await message.answer(f"✅ Отлично! Буду будить тебя в {text}.")
    await message.answer("Меню всегда под рукой снизу экрана 👇", reply_markup=main_menu_kb())


@router.message(Command("timezone"))
async def cmd_timezone(message: Message):
    parts = (message.text or "").split()
    if len(parts) != 2 or not re.match(r"^[+-]?\d{1,2}$", parts[1]):
        await message.answer("Укажи смещение от UTC, например: /timezone +3")
        return
    offset = int(parts[1])
    await db.set_timezone(message.from_user.id, offset)
    await message.answer(f"✅ Часовой пояс обновлён: UTC{offset:+d}")


@router.message(Command("wake_time"))
@router.message(F.text == BTN_WAKE_TIME)
async def cmd_change_wake_time(message: Message, state: FSMContext):
    user = await db.get_user_by_tg_id(message.from_user.id)
    if not user or not user["email_verified"]:
        await message.answer("Сначала пройди регистрацию через /start")
        return
    await state.clear()
    current = f" (сейчас: {user['wake_time']})" if user["wake_time"] else ""
    await message.answer(f"⏰ Выбери новое время пробуждения{current}:", reply_markup=kb.wake_time_kb())
