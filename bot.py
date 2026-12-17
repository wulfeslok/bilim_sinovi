import asyncio
import json
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

BOT_TOKEN = "8876244305:AAE0VEUYUvJ3gMbtrXgbzMAzxhRt40oR60M"
ADMIN_ID = 6005920687
DATA_FILE = "bilim_data.json"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

DEFAULT_DATA = {
    "scores": {},
    "questions": {
        "Informatika": [
            {
                "q": "while (i <= 5) siklida i++ unutilsa nima bo'ladi?",
                "options": ["Xato beradi", "Cheksiz sikl", "1 marta ishlaydi", "Hech narsa"],
                "correct": 1,
                "exp": "O'zgaruvchi oshmagani uchun shart doim True bo'lib qoladi."
            },
            {
                "q": "Python-da ro'yxat (list) qaysi qavslar bilan yoziladi?",
                "options": ["()", "{}", "[]", "<>"],
                "correct": 2,
                "exp": "Kvadrat qavslar [] ro'yxat (list) yaratish uchun ishlatiladi."
            }
        ],
        "Matematika": [
            {
                "q": "2x + 6 = 14 tenglamaning ildizi nechaga teng?",
                "options": ["3", "4", "5", "10"],
                "correct": 1,
                "exp": "2x = 14 - 6 => 2x = 8 => x = 4."
            },
            {
                "q": "Uchburchakning ichki burchaklari yig'indisi necha gradus?",
                "options": ["90°", "180°", "270°", "360°"],
                "correct": 1,
                "exp": "Har qanday tekis uchburchak burchaklari yig'indisi 180° ga teng."
            }
        ],
        "Ingliz tili": [
            {
                "q": "'Achieve' so'zining to'g'ri tarjimasi nima?",
                "options": ["Yo'qotmoq", "Erishmoq", "Boshlamoq", "Kutmoq"],
                "correct": 1,
                "exp": "Achieve — maqsadga erishmoq."
            }
        ]
    }
}

def load_data():
    if not os.path.exists(DATA_FILE):
        save_data(DEFAULT_DATA)
        return DEFAULT_DATA
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

db = load_data()

class AddQuestionFSM(StatesGroup):
    subject = State()
    question = State()
    options = State()
    correct_idx = State()

def main_kb(uid: int):
    kb = [
        [KeyboardButton(text="🎯 Test boshlash")],
        [KeyboardButton(text="📊 Natijam"), KeyboardButton(text="🏆 Top-10 Reyting")]
    ]
    if uid == ADMIN_ID:
        kb.append([KeyboardButton(text="➕ Savol qo'shish")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    uid = str(message.from_user.id)
    if uid not in db["scores"]:
        db["scores"][uid] = {"name": message.from_user.full_name, "points": 0}
        save_data(db)
    await message.answer(
        "🧠 <b>Bilim sinovi</b> viktorina botiga xush kelibsiz!\nTo'g'ri javoblar uchun <b>+10 ball</b> oling va reytingda 1-o'ringa chiqing!",
        parse_mode="HTML",
        reply_markup=main_kb(message.from_user.id)
    )

@dp.message(Command("test"))
@dp.message(F.text == "🎯 Test boshlash")
async def choose_subject(message: types.Message):
    buttons = [[InlineKeyboardButton(text=subj, callback_data=f"quiz_{subj}_0")] for subj in db["questions"].keys()]
    await message.answer("📚 Fanni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(F.data.startswith("quiz_"))
async def send_question(callback: types.CallbackQuery):
    _, subj, idx_str = callback.data.split("_")
    idx = int(idx_str)
    q_list = db["questions"].get(subj, [])

    if idx >= len(q_list):
        pts = db["scores"].get(str(callback.from_user.id), {}).get("points", 0)
        return await callback.message.edit_text(
            f"🏁 <b>{subj}</b> bo'yicha test yakunlandi!\nSizning umumiy balingiz: <b>{pts} ball</b>",
            parse_mode="HTML"
        )

    item = q_list[idx]
    buttons = [
        [InlineKeyboardButton(text=opt, callback_data=f"ans_{subj}_{idx}_{i}")]
        for i, opt in enumerate(item["options"])
    ]
    text = f"📘 <b>{subj} · {idx + 1}-savol ({len(q_list)} tadan)</b>\n\n{item['q']}"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(F.data.startswith("ans_"))
async def check_answer(callback: types.CallbackQuery):
    _, subj, idx_str, chosen_str = callback.data.split("_")
    idx, chosen = int(idx_str), int(chosen_str)
    item = db["questions"][subj][idx]
    uid = str(callback.from_user.id)

    if uid not in db["scores"]:
        db["scores"][uid] = {"name": callback.from_user.full_name, "points": 0}

    if chosen == item["correct"]:
        db["scores"][uid]["points"] += 10
        save_data(db)
        res = f"✅ <b>To'g'ri! +10 ball</b>\n💡 <i>{item['exp']}</i>"
    else:
        correct_text = item["options"][item["correct"]]
        res = f"❌ <b>Xato!</b> To'g'ri javob: <b>{correct_text}</b>\n💡 <i>{item['exp']}</i>"

    next_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Keyingi savol", callback_data=f"quiz_{subj}_{idx + 1}")]
    ])
    await callback.message.edit_text(
        f"{callback.message.text}\n\n{res}\nJami: <b>{db['scores'][uid]['points']} ball</b>",
        parse_mode="HTML",
        reply_markup=next_kb
    )

@dp.message(Command("natijam"))
@dp.message(F.text == "📊 Natijam")
async def my_score(message: types.Message):
    uid = str(message.from_user.id)
    pts = db["scores"].get(uid, {}).get("points", 0)
    sorted_users = sorted(db["scores"].items(), key=lambda x: x[1]["points"], reverse=True)
    rank = next((i + 1 for i, (k, _) in enumerate(sorted_users) if k == uid), 1)
    await message.answer(f"👤 <b>Sizning natijangiz:</b>\n🏅 Ball: <b>{pts}</b>\n📈 Reytingdagi o'rningiz: <b>{rank}-o'rin</b>", parse_mode="HTML")

@dp.message(Command("top"))
@dp.message(F.text == "🏆 Top-10 Reyting")
async def top_players(message: types.Message):
    sorted_users = sorted(db["scores"].items(), key=lambda x: x[1]["points"], reverse=True)[:10]
    lines = ["🏆 <b>ENG YAXSHI 10 O'QUVCHI:</b>\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, (_, info) in enumerate(sorted_users):
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(f"{prefix} <b>{info['name']}</b> — {info['points']} ball")
    await message.answer("\n".join(lines), parse_mode="HTML")

# --- ADMIN: SAVOL QO'SHISH ---
@dp.message(F.text == "➕ Savol qo'shish")
async def add_q_start(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(AddQuestionFSM.subject)
    await message.answer("Qaysi fanga savol qo'shasiz? (masalan: Informatika, Matematika):")

@dp.message(AddQuestionFSM.subject)
async def add_q_subj(message: types.Message, state: FSMContext):
    await state.update_data(subject=message.text.strip())
    await state.set_state(AddQuestionFSM.question)
    await message.answer("Savol matnini yozing:")

@dp.message(AddQuestionFSM.question)
async def add_q_text(message: types.Message, state: FSMContext):
    await state.update_data(question=message.text.strip())
    await state.set_state(AddQuestionFSM.options)
    await message.answer("4 ta javob variantini vergul bilan ajratib yozing:\n<i>Masalan: 10, 20, 30, 40</i>", parse_mode="HTML")

@dp.message(AddQuestionFSM.options)
async def add_q_opts(message: types.Message, state: FSMContext):
    opts = [o.strip() for o in message.text.split(",")]
    if len(opts) != 4:
        return await message.answer("⚠️ Iltimos, aynan 4 ta variantni vergul bilan yozing!")
    await state.update_data(options=opts)
    await state.set_state(AddQuestionFSM.correct_idx)
    await message.answer("To'g'ri javob nechanchi o'rinda? (1, 2, 3 yoki 4 raqamini yozing):")

@dp.message(AddQuestionFSM.correct_idx)
async def add_q_done(message: types.Message, state: FSMContext):
    if message.text.strip() not in ["1", "2", "3", "4"]:
        return await message.answer("1 dan 4 gacha raqam kiriting:")
    data = await state.get_data()
    subj = data["subject"]
    db["questions"].setdefault(subj, []).append({
        "q": data["question"],
        "options": data["options"],
        "correct": int(message.text.strip()) - 1,
        "exp": "O'qituvchi tomonidan qo'shilgan savol."
    })
    save_data(db)
    await state.clear()
    await message.answer(f"✅ Savol <b>{subj}</b> faniga qo'shildi!", parse_mode="HTML", reply_markup=main_kb(ADMIN_ID))

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())