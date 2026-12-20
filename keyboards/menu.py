from vkbottle import Keyboard, KeyboardButtonColor, Text

def main_menu():
    kb = Keyboard(one_time=False)
    kb.add(Text("🤖 Создать сообщество"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("📂 Мои сообщества"), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def cancel_menu():
    kb = Keyboard(one_time=True)
    kb.add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()
