import logging
from threading import Thread
from flask import Flask, request, render_template_string
from vkbottle import Bot, Keyboard, KeyboardButtonColor, Text
from config import VK_FACTORY_TOKEN, OWNER_ID
from database.db import init_db, add_user, set_state, get_state, clear_state, save_group, get_groups
from services.vk_api import make_oauth_url, exchange_code, create_community
from keyboards.menu import main_menu, cancel_menu

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("vk-factory")
bot = Bot(token=VK_FACTORY_TOKEN)
app = Flask(__name__)

PENDING = {}

def page(title, body):
    return render_template_string("""
    <!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{{ title }}</title><body style="font:16px Arial;max-width:680px;margin:40px auto;padding:0 18px;background:#f5f7fa;color:#17212b">
    <main style="background:white;padding:28px;border-radius:16px">
    <h2>{{ title }}</h2>{{ body|safe }}
    </main></body></html>""", title=title, body=body)

@bot.on.message(text=["Начать", "начать", "/start", "Меню", "меню"])
async def start(message):
    add_user(message.from_id)
    clear_state(message.from_id)
    await message.answer(
        "Привет! Это VK FACTORY — мастер создания сообществ ВКонтакте.\\n\\n"
        "Нажми «Создать сообщество», чтобы пройти настройку. Для создания потребуется "
        "войти в VK на официальной странице авторизации. Пароль и коды подтверждения "
        "боту отправлять не нужно.",
        keyboard=main_menu()
    )

@bot.on.message(text="🤖 Создать сообщество")
async def begin_create(message):
    add_user(message.from_id)
    set_state(message.from_id, "title", "")
    await message.answer("Как назовём сообщество? Отправь название одним сообщением.", keyboard=cancel_menu())

@bot.on.message(text="❌ Отмена")
async def cancel(message):
    clear_state(message.from_id)
    await message.answer("Создание отменено.", keyboard=main_menu())

@bot.on.message()
async def wizard(message):
    uid = message.from_id
    state = get_state(uid)
    if not state:
        return
    value = (message.text or "").strip()
    if not value:
        await message.answer("Отправь текстовое значение.")
        return
    if state["step"] == "title":
        if len(value) > 100:
            await message.answer("Название слишком длинное. Максимум 100 символов.")
            return
        set_state(uid, "description", value)
        await message.answer("Теперь отправь описание сообщества (до 500 символов). Если описание не нужно, отправь дефис.")
    elif state["step"] == "description":
        if value != "-" and len(value) > 500:
            await message.answer("Описание слишком длинное. Максимум 500 символов.")
            return
        set_state(uid, "type", {"title": state["data"], "description": "" if value == "-" else value})
        await message.answer("Выбери тип сообщества: «Группа» или «Публичная страница».", keyboard=type_menu())
    elif state["step"] == "type":
        normalized = value.lower()
        if normalized not in ("группа", "публичная страница"):
            await message.answer("Выбери «Группа» или «Публичная страница» кнопкой.")
            return
        data = state["data"]
        data["type"] = "group" if normalized == "группа" else "page"
        set_state(uid, "confirm", data)
        await message.answer(
            f"Проверь настройки:\\nНазвание: {data['title']}\\nОписание: {data['description'] or 'не указано'}\\n"
            f"Тип: {normalized}\\n\\nНажми «Подтвердить создание».",
            keyboard=confirm_menu()
        )
    elif state["step"] == "confirm":
        if value != "✅ Подтвердить создание":
            await message.answer("Нажми кнопку подтверждения или отмени создание.")
            return
        data = state["data"]
        clear_state(uid)
        try:
            url = make_oauth_url(uid, data)
            await message.answer(
                "Настройки сохранены. Для создания сообщества подтверди доступ на официальной странице VK:\\n\\n"
                + url + "\\n\\nПосле подтверждения VK вернёт тебя на страницу результата. "
                "Токен бот не показывает и не просит отправлять в чат."
            )
        except Exception:
            log.exception("Could not create OAuth URL")
            await message.answer("Не удалось подготовить авторизацию. Администратору нужно проверить настройки приложения VK.")

def type_menu():
    kb = Keyboard(one_time=True)
    kb.add(Text("Группа"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("Публичная страница"), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()

def confirm_menu():
    kb = Keyboard(one_time=True)
    kb.add(Text("✅ Подтвердить создание"), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()

@bot.on.message(text="📂 Мои сообщества")
async def my_groups(message):
    rows = get_groups(message.from_id)
    if not rows:
        await message.answer("Пока нет сохранённых сообществ.", keyboard=main_menu())
        return
    lines = ["Твои сообщества:"]
    for title, gid, url in rows:
        lines.append(f"• {title}\\n{url}")
    await message.answer("\\n\\n".join(lines), keyboard=main_menu())

@app.get("/oauth/callback")
def oauth_callback():
    error = request.args.get("error")
    if error:
        return page("Авторизация отменена", "Ты не предоставил доступ. Вернись в VK FACTORY и попробуй снова.")
    code = request.args.get("code")
    state = request.args.get("state")
    if not code or not state:
        return page("Не удалось завершить", "VK не вернул необходимые параметры. Начни создание заново в VK FACTORY."), 400
    try:
        payload = PENDING.pop(state, None)
        if not payload:
            return page("Ссылка устарела", "Запрос не найден или уже использован. Начни создание заново в VK FACTORY."), 400
        token = exchange_code(code)
        community = create_community(token, payload["title"], payload["description"], payload["type"])
        gid = community["id"]
        link = community.get("url") or f"https://vk.com/club{gid}"
        save_group(payload["user_id"], gid, payload["title"], link)
        return page("Сообщество создано!", f"<p><b>{payload['title']}</b></p><p><a href='{link}'>{link}</a></p><p>Открой сообщество и заверши настройку функций бота в его управлении.</p>")
    except Exception as exc:
        log.exception("VK callback error")
        return page("Ошибка создания", "VK не разрешил создать сообщество или настройки приложения неверны. Вернись в VK FACTORY и попробуй снова."), 500

def run_web():
    app.run(host="0.0.0.0", port=8080)

if __name__ == "__main__":
    init_db()
    Thread(target=run_web, daemon=True).start()
    bot.run_forever()
