import asyncio, os, re, logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    BotCommand
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9017096822:AAFfpm0FiVgt826knRIO0X9-7KwRlF8qLlQ")
PHOTO_PATH = os.getenv("PHOTO_PATH", "photo.jpg")

QUESTIONS = [
    ("Какой город считается родиной традиции наряжать ёлку на Новый год в России 🌲💗?",
     ["Москва", "Санкт-Петербург", "Нижний Новгород", "Великий Устюг"], 1),
    ("Как зовут мальчика, которого случайно оставили одного дома на Рождество😛?",
     ["Гарри", "Кевин", "Чарли", "Том"], 1),
    ("В каком городе живёт Женя Лукашин в фильме «Ирония судьбы, или С лёгким паром!»🦄🪽?",
     ["Москва", "Санкт-Петербург", "Новосибирск", "Киев"], 0),
    ("Что, согласно старой примете, нельзя делать в первые минуты Нового года, чтобы не провести весь год в хлопотах?🌸",
     ["Смеяться", "Убирать и выносить мусор", "Обнимать близких", "Смотреть на часы"], 1),
    ("Сколько ударов курантов традиционно отсчитывают наступление Нового года?🤗",
     ["10", "11", "12", "24"], 2),
    ("Что в некоторых странах кладут в новогодний пирог, чтобы найти его и получить удачу?🫂💗",
     ["Монетку", "Пуговицу", "Маленький ключ", "Бусину"], 0),
    ("Как зовут зелёного персонажа, который пытался украсть Рождество?💗🪽",
     ["Шрек", "Гринч", "Халк", "Шрек-младший"], 1),
    ("Какой месяц открывает новый календарный год?😛🤙",
     ["Декабрь", "Февраль", "Январь", "Март"], 2),
    ("Как называется украшение из множества маленьких лампочек?🤗💗",
     ["Гирлянда", "Мишура", "Дождик", "Серпантин"], 0),
    ("В какой стране существует традиция съедать 12 виноградин под бой часов в новогоднюю ночь?😌💗",
     ["Испания", "Япония", "Канада", "Египет"], 0),
    ("Почему снежинки имеют шесть лучей?😛💗",
     ["Так их рисуют художники", "Из-за особенностей строения молекул воды",
      "Из-за сильного ветра", "Из-за температуры воздуха"], 1),
    ("Что символизирует фейерверк в новогоднюю ночь?😌🦄🪽",
     ["Начало каникул", "Праздник и наступление нового года",
      "Приход весны", "Окончание зимы"], 1),
    ("Как называется блестящее украшение, которым часто обматывают ёлку?🌲💗",
     ["Вата", "Мишура", "Бумага", "Лента для подарков"], 1),
    ("Какой праздник отмечают 1 января?🎅💗",
     ["Рождество", "День рождения зимы", "Новый год", "День снега"], 2),
    ("Что принято делать с календарём, когда заканчивается год?🌲🎅",
     ["Перевернуть на следующий год", "Поставить в холодильник",
      "Закопать в снег", "Повесить вверх ногами"], 0),
]

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
games, user_game, seq = {}, {}, 0

def new_game(host_id):
    global seq
    seq += 1
    games[seq] = {"host": host_id, "players": {}, "started": False}
    return seq

def kb_options(q_idx, opts):
    rows = [[InlineKeyboardButton(text=o, callback_data=f"a:{q_idx}:{i}")] for i, o in enumerate(opts)]
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def ask_question(user_id, gid):
    g = games.get(gid)
    if not g or user_id not in g["players"]: return
    p = g["players"][user_id]; qi = p["q"]
    if qi >= len(QUESTIONS):
        await finish_if_done(gid); return
    text, opts, _ = QUESTIONS[qi]
    await bot.send_message(user_id, f"Вопрос {qi+1}/15\n\n{text}", reply_markup=kb_options(qi, opts))

async def finish_if_done(gid):
    g = games.get(gid)
    if not g or g.get("finished"): return
    if all(p["q"] >= len(QUESTIONS) for p in g["players"].values()):
        g["finished"] = True
        order = sorted(g["players"].items(), key=lambda kv: (-kv[1]["score"], kv[1]["nick"].lower()))
        medals = ["🥇","🥈","🥉"]
        lines = [f"{medals[i] if i < len(medals) else str(i+1)+'.'} {p['nick']} — {p['score']} балл(ов)" for i,(uid,p) in enumerate(order)]
        rating = "🏆 <b>Рейтинг игроков:</b>\n\n" + "\n".join(lines)
        for uid in g["players"]:
            try:
                await bot.send_message(uid, "молодцы зайки, вот результаты 😛💗\n\n" + rating)
                if os.path.exists(PHOTO_PATH):
                    await bot.send_photo(uid, open(PHOTO_PATH, "rb"))
                await bot.send_message(uid, "тася хакерша жоская 🦄🪽")
            except Exception as e:
                logging.exception("send finish: %s", e)

@dp.message(Command("start"))
async def cmd_start(m: Message):
    if m.from_user.id in user_game and user_game[m.from_user.id] in games:
        await m.answer("Ты уже в игре 😛"); return
    await m.answer("Привет! Отправь ссылку на группу со всеми участниками игры или в лс 🦄🤗\nНапример: https://t.me/mygruppa")

@dp.message(Command("help"))
async def cmd_help(m: Message):
    await m.answer("Инструкция:\n1) Отправь ссылку на группу.\n2) Нажми «Участвовать».\n3) Придумай ник.\n4) Отвечай на 15 вопросов.\n5) Смотри рейтинг 💗")

LINK_RE = re.compile(r"(?:https?://)?t\.me/(?:joinchat/)?([A-Za-z0-9_+\-]+)")

@dp.message(F.text.regexp(LINK_RE.pattern))
async def on_link(m: Message):
    if m.from_user.id in user_game and user_game[m.from_user.id] in games: return
    match = LINK_RE.search(m.text or "")
    if not match: return
    uname = match.group(1).lstrip("+")
    gid = new_game(m.from_user.id)
    invite = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Участвовать 🎮", callback_data=f"join:{gid}")]])
    try:
        await bot.send_message(f"@{uname}", "🎄 <b>Новогодняя викторина!</b> 🎄\n\nЗалетай в игру — нажми кнопку ниже 👇", reply_markup=invite)
        await m.answer("Кинул приглашение в группу 💗")
    except Exception as e:
        logging.warning("не смог написать в группу: %s", e)
        await m.answer("⚠️ Не смог написать в группу. Проверь, что бот добавлен в группу и ссылка вида t.me/xxx.\nПока перешли это сообщение в группу:", reply_markup=invite)

@dp.callback_query(F.data.startswith("join:"))
async def on_join(cb: CallbackQuery):
    gid = int(cb.data.split(":")[1]); g = games.get(gid)
    if not g: await cb.answer("Игра не найдена"); return
    if g["started"]: await cb.answer("Игра уже началась 😌"); return
    uid = cb.from_user.id
    if uid in g["players"]: await cb.answer("Ты уже в игре 😛"); return
    g["players"][uid] = {"nick": None, "score": 0, "q": 0}
    user_game[uid] = gid
    await cb.answer("Ты в игре 🎄")
    await bot.send_message(uid, "придумай себе ник 😛🤙")

@dp.message(F.text)
async def on_text(m: Message):
    uid = m.from_user.id; gid = user_game.get(uid); g = games.get(gid) if gid else None
    if not g or uid not in g["players"]: return
    p = g["players"][uid]
    if p["nick"] is None:
        nick = (m.text or "").strip()
        if not nick or len(nick) > 32:
            await m.answer("Ник 1–32 символа 😛"); return
        p["nick"] = nick
        await m.answer(f"Отлично, {nick}! Ждём остальных участников… ⏳")
        if len(g["players"]) >= 2 and not g["started"]:
            g["started"] = True
            for puid in list(g["players"].keys()):
                await bot.send_message(puid, "🎉 Игра начинается! Поехали 😛")
                await ask_question(puid, gid)

@dp.callback_query(F.data.startswith("a:"))
async def on_answer(cb: CallbackQuery):
    _, qi_s, opt_s = cb.data.split(":"); qi, oi = int(qi_s), int(opt_s)
    uid = cb.from_user.id; gid = user_game.get(uid); g = games.get(gid) if gid else None
    if not g or uid not in g["players"]: await cb.answer("Игра не найдена"); return
    p = g["players"][uid]
    if p["q"] != qi: await cb.answer("Ты уже ответил на этот вопрос"); return
    _, _, correct = QUESTIONS[qi]
    if oi == correct: p["score"] += 1
    p["q"] += 1
    await cb.answer("✅ Верно! +1" if oi == correct else "❌ Неверно")
    try: await cb.message.edit_reply_markup(reply_markup=None)
    except Exception: pass
    await ask_question(uid, gid)
    await finish_if_done(gid)

async def main():
    await bot.set_my_commands([BotCommand(command="start", description="Начать"), BotCommand(command="help", description="Как играть")])
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())