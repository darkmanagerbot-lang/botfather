import secrets
import requests
from urllib.parse import urlencode
from config import VK_APP_ID, VK_APP_SECRET, VK_REDIRECT_URI
from main_state import PENDING

API_VERSION = "5.199"

def make_oauth_url(user_id, data):
    state = secrets.token_urlsafe(32)
    PENDING[state] = {"user_id": user_id, **data}
    params = {
        "client_id": VK_APP_ID,
        "redirect_uri": VK_REDIRECT_URI,
        "response_type": "code",
        "state": state,
        "scope": "groups",
    }
    return "https://oauth.vk.com/authorize?" + urlencode(params)

def exchange_code(code):
    response = requests.post("https://oauth.vk.com/access_token", data={
        "client_id": VK_APP_ID, "client_secret": VK_APP_SECRET,
        "redirect_uri": VK_REDIRECT_URI, "code": code
    }, timeout=20)
    response.raise_for_status()
    data = response.json()
    if "error" in data or not data.get("access_token"):
        raise RuntimeError(data.get("error_description", "VK OAuth failed"))
    return data["access_token"]

def create_community(user_token, title, description, community_type):
    # groups.create supports group/page/event types; event creation is intentionally not exposed in this wizard.
    response = requests.post("https://api.vk.com/method/groups.create", data={
        "access_token": user_token, "v": API_VERSION,
        "title": title, "type": community_type
    }, timeout=20)
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(data["error"].get("error_msg", "VK API error"))
    result = data.get("response", {})
    gid = result.get("id") if isinstance(result, dict) else result
    if not gid:
        raise RuntimeError("VK API не вернул ID сообщества.")
    if description:
        edit = requests.post("https://api.vk.com/method/groups.edit", data={
            "access_token": user_token, "v": API_VERSION,
            "group_id": gid, "description": description
        }, timeout=20)
        edit.raise_for_status()
        edit_data = edit.json()
        if "error" in edit_data:
            raise RuntimeError(edit_data["error"].get("error_msg", "Не удалось установить описание"))
    return {"id": gid, "url": f"https://vk.com/club{gid}"}
