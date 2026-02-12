"""
Читаем посты по обновлениям (бот) и публикуем в группу ВК.
Запуск: python read_updates.py или vk_parser.exe (рядом — .env).
"""
import json
import os
import shutil
import sys
import tempfile
import urllib.request
from dotenv import load_dotenv

# При запуске как exe — ищем .env в папке с exe
if getattr(sys, "frozen", False):
    app_dir = os.path.dirname(sys.executable)
    os.chdir(app_dir)
load_dotenv()

from vk_api import VkApi
from vk_api.upload import VkUpload

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID_FILTER = os.getenv("TELEGRAM_CHAT_ID")
VK_TOKEN = os.getenv("VK_ACCESS_TOKEN")
VK_GROUP_ID = os.getenv("VK_GROUP_ID")
STATE_FILE = os.getenv("STATE_FILE", "state.json")
BASE = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""


def api(method, params=None):
    url = f"{BASE}/{method}"
    data = json.dumps(params or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read().decode())
    if not out.get("ok"):
        raise RuntimeError(out.get("description", "API error"))
    return out.get("result")


def get_post(update):
    post = update.get("channel_post") or update.get("message")
    if not post:
        return None
    chat = post.get("chat") or {}
    if chat.get("type") in ("channel", "supergroup"):
        return post
    return None


def load_offset():
    if not os.path.exists(STATE_FILE):
        return 0
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return int(json.load(f).get("last_update_id", 0))
    except (json.JSONDecodeError, ValueError):
        return 0


def save_offset(update_id):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_update_id": update_id}, f, ensure_ascii=False)


def download_photo(file_id, dest_dir):
    """Скачать фото по file_id, вернуть путь к файлу."""
    info = api("getFile", {"file_id": file_id})
    path = info.get("file_path")
    if not path:
        return None
    url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{path}"
    local = os.path.join(dest_dir, os.path.basename(path) or "photo.jpg")
    try:
        urllib.request.urlretrieve(url, local)
        return local
    except Exception:
        return None


def post_to_vk(text, photo_paths):
    """Опубликовать пост в группу ВК."""
    session = VkApi(token=VK_TOKEN)
    vk = session.get_api()
    upload = VkUpload(session)
    gid = int(VK_GROUP_ID)
    attachments = []
    for path in (photo_paths or []):
        try:
            photo = upload.photo_wall(path, group_id=gid)
            if photo:
                p = photo[0]
                attachments.append(f"photo{p['owner_id']}_{p['id']}")
        except Exception:
            continue
    params = {"owner_id": -gid, "message": text or ""}
    if attachments:
        params["attachments"] = ",".join(attachments)
    vk.wall.post(**params)


def main():
    if not BOT_TOKEN or BOT_TOKEN.startswith("сюда"):
        print("В .env нужен TELEGRAM_BOT_TOKEN.")
        return
    if not VK_TOKEN or not VK_GROUP_ID:
        print("В .env нужны VK_ACCESS_TOKEN и VK_GROUP_ID.")
        return

    print("1) Бот...")
    try:
        me = api("getMe")
        print(f"   @{me.get('username')}")
    except Exception as e:
        print("   Ошибка:", e)
        return

    print("2) Webhook сброшен.")
    try:
        api("deleteWebhook", {"drop_pending_updates": False})
    except Exception:
        pass

    offset = load_offset()
    print(f"3) Ожидаю новое сообщение (30 сек), offset={offset}...")
    try:
        updates = api("getUpdates", {
            "offset": offset + 1,
            "timeout": 30,
            "allowed_updates": ["channel_post", "message"],
        })
    except Exception as e:
        print("Ошибка:", e)
        return

    updates = [u for u in updates if get_post(u) is not None]
    if CHAT_ID_FILTER:
        cid = int(CHAT_ID_FILTER.strip())
        updates = [u for u in updates if get_post(u).get("chat", {}).get("id") == cid]

    if not updates:
        print("За 30 сек ничего не пришло. Отправь сообщение в канал/группу.")
        return

    temp_dir = tempfile.mkdtemp(prefix="vk_parser_")
    try:
        for u in updates:
            post = get_post(u)
            text = (post.get("text") or post.get("caption") or "").strip()
            photos = post.get("photo") or []
            file_id = photos[-1].get("file_id") if photos else None
            photo_paths = []
            if file_id:
                path = download_photo(file_id, temp_dir)
                if path:
                    photo_paths.append(path)
            try:
                post_to_vk(text, photo_paths)
                print("   Опубликовано в ВК.")
            except Exception as e:
                print("   Ошибка ВК:", e)
            save_offset(u["update_id"])
    finally:
        if os.path.isdir(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
