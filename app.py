import json
import logging
import os
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse

MAX_PDF = 10 * 1024 * 1024
COOLDOWN = 60  # секунд между заявками с одного IP
INDEX = Path(__file__).with_name("index.html")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
last_sent: dict[str, float] = {}


def tg_call(method: str, body: bytes, content_type: str) -> None:
    token = os.environ["BOT_TOKEN"]
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=body,
        headers={"Content-Type": content_type},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        if not json.load(resp).get("ok"):
            raise OSError("Telegram вернул ok=false")


def send_message(text: str) -> None:
    body = json.dumps({"chat_id": os.environ["CHAT_ID"], "text": text}).encode()
    tg_call("sendMessage", body, "application/json")


def send_pdf(filename: str, data: bytes, caption: str) -> None:
    boundary = uuid.uuid4().hex
    body = bytearray()
    for name, value in (("chat_id", os.environ["CHAT_ID"]), ("caption", caption)):
        body += (f"--{boundary}\r\nContent-Disposition: form-data; "
                 f'name="{name}"\r\n\r\n{value}\r\n').encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; "
             f'name="document"; filename="{filename}"\r\n'
             "Content-Type: application/pdf\r\n\r\n").encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()
    tg_call("sendDocument", bytes(body), f"multipart/form-data; boundary={boundary}")


@app.middleware("http")
async def limit_size(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or int(length) > MAX_PDF + 100_000:
            return JSONResponse({"detail": "Файл больше 10 МБ."}, status_code=413)
    return await call_next(request)


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.post("/signup")
def signup(
    request: Request,
    name: str = Form(..., max_length=60),
    messenger: str = Form(..., pattern="^(Telegram|Discord)$"),
    nick: str = Form(..., min_length=2, max_length=40),
    about: str = Form(..., min_length=10, max_length=2000),
    website: str = Form(""),  # ловушка для спам-ботов
    sheet: UploadFile = File(...),
):
    if website:
        return {"ok": True}

    ip = request.client.host if request.client else "?"
    if time.monotonic() - last_sent.get(ip, -COOLDOWN) < COOLDOWN:
        raise HTTPException(429, "Заявка уже отправлена. Подожди минуту.")

    data = sheet.file.read(MAX_PDF + 1)
    if len(data) > MAX_PDF:
        raise HTTPException(413, "Файл больше 10 МБ.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Это не PDF. Прикрепи лист персонажа в PDF.")

    name, nick = " ".join(name.split()), " ".join(nick.split())
    safe = "".join(c for c in name if c.isalnum() or c in " -_").strip() or "hero"
    text = (f"🎲 Новая заявка на игру\n\nИмя: {name}\n"
            f"{messenger}: {nick}\n\nО себе:\n{about.strip()}")
    try:
        send_message(text)
        send_pdf(f"{safe}.pdf", data, f"Лист персонажа: {name}, {nick}")
    except (OSError, KeyError, ValueError) as error:
        # только тип и код: в тексте ошибки не должен оказаться токен
        logging.error("Telegram: %s %s", type(error).__name__, getattr(error, "code", ""))
        raise HTTPException(502, "Не получилось отправить заявку. Попробуй ещё раз позже.")

    last_sent[ip] = time.monotonic()
    return {"ok": True}
