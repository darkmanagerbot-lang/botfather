import os
VK_FACTORY_TOKEN = os.getenv("VK_FACTORY_TOKEN", "")
VK_APP_ID = os.getenv("VK_APP_ID", "")
VK_APP_SECRET = os.getenv("VK_APP_SECRET", "")
VK_REDIRECT_URI = os.getenv("VK_REDIRECT_URI", "")
if not VK_FACTORY_TOKEN:
    raise RuntimeError("Не задана переменная VK_FACTORY_TOKEN.")
if not VK_APP_ID or not VK_APP_SECRET or not VK_REDIRECT_URI:
    raise RuntimeError("Задайте VK_APP_ID, VK_APP_SECRET и VK_REDIRECT_URI.")
