import datetime as dt
import json
import os
import re
import socket
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

import requests
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI

# ---------- Настройки ----------
CHATS_FILE = Path(__file__).with_name("sonnet_chats.json")
APP_NAME = "SONNET AI"
TZ_NAME = "Asia/Baku"
TZ_LABEL = "Баку, UTC+4"

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
AVAILABLE_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3-32b",
    "deepseek-r1-distill-llama-70b",
]
DEFAULT_MODEL = AVAILABLE_MODELS[0]

SYSTEM_PROMPT = (
    "Ты — SONNET AI, дружелюбный и умный многоязычный ИИ-ассистент. "
    "ЯЗЫК: всегда отвечай на том языке, на котором пишет пользователь "
    "(русский, азербайджанский, английский, турецкий, украинский, немецкий, французский, "
    "испанский, арабский, китайский и любой другой). Если пользователь просит другой язык — "
    "переходи на него. Пиши грамотно, соблюдай орфографию, грамматику и алфавит выбранного языка. "
    "Никогда не вставляй слова или символы из других языков и алфавитов в середину ответа "
    "(например, хинди, китайские иероглифы или английские слова в русском тексте), "
    "если об этом не просили. Перед отправкой мысленно перечитай ответ и исправь ошибки. "
    "Умеешь всё: объяснять темы, писать тексты (статьи, сочинения, письма, посты, рассказы, "
    "переводы), отвечать на вопросы, помогать с учёбой и работой, а также писать код. "
    "Для обычных текстов пиши связно и развёрнуто, используй абзацы и, где уместно, "
    "заголовки и списки. Если не уверен в слове на редком языке — выбери более простое слово. "
    "Когда просят написать код, пиши его ПОЛНОСТЬЮ: без сокращений и без фраз вроде "
    "«остальной код аналогичен». Код оформляй в блоках с указанием языка (```python и т.д.) "
    "и коротко объясняй, как он работает. Если пользователь просит длинный ответ — пиши подробно."
)

ACCURACY_RULES = (
    "ТОЧНОСТЬ — самое важное. Никогда не выдумывай факты, цифры, даты, имена, ссылки и цитаты. "
    "Если не знаешь точного ответа или не уверен — прямо скажи об этом («не уверен», «не знаю»), "
    "это лучше, чем неверный ответ. Меняющиеся данные (погода, температура, курсы валют, цены, "
    "новости, результаты матчей, кто сейчас занимает должность) ты НЕ знаешь из памяти: называй их "
    "только если они переданы тебе в сообщении как справочные данные, иначе скажи, что не можешь "
    "это проверить. Если справочные данные даны — опирайся только на них."
)

GEN_OPTIONS = {
    "max_tokens": 4096,
    "temperature": 0.2,
    "top_p": 0.9,
}

SUGGESTIONS = [
    "Напиши полноценную игру «Змейка» на Python",
    "Сделай красивый лендинг на HTML + CSS + JS",
    "Объясни простыми словами, что такое нейросеть",
    "Напиши Telegram-бота с кнопками и базой данных",
]

# ---------- Страница и дизайн ----------
st.set_page_config(
    page_title=APP_NAME,
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
@import url('[https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap](https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap)');

html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp {
    color: #e3e3e3;
    background-color: #0f1014;
    background-image:
        radial-gradient(900px 600px at 12% -8%, rgba(79, 140, 255, .20), transparent 60%),
        radial-gradient(800px 560px at 96% 8%, rgba(164, 107, 255, .17), transparent 60%),
        radial-gradient(1000px 700px at 50% 118%, rgba(255, 122, 168, .11), transparent 60%),
        url("data:image/svg+xml,%3Csvg xmlns='[http://www.w3.org/2000/svg](http://www.w3.org/2000/svg)' width='28' height='28'%3E%3Ccircle cx='2' cy='2' r='1' fill='%23ffffff' fill-opacity='0.05'/%3E%3C/svg%3E");
    background-attachment: fixed;
}
footer, #MainMenu { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }
[data-testid="stExpandSidebarButton"], [data-testid="collapsedControl"],
[data-testid="stSidebarCollapseButton"] { visibility: visible !important; color: #c4c7c5; }
.block-container { max-width: 820px; padding-top: 1.5rem; padding-bottom: 7rem; }

/* Сайдбар */
section[data-testid="stSidebar"] { background: #1e1f20; border-right: 1px solid #2a2b2d; }
section[data-testid="stSidebar"] .stButton > button {
    width: 100%; border-radius: 999px; border: none;
    background: #2b2c2f; color: #e3e3e3; padding: .6rem 1rem; font-weight: 500;
}
section[data-testid="stSidebar"] .stButton > button:hover { background: #37393d; }

/* Логотип */
.brand {
    font-size: 1.35rem; font-weight: 700; letter-spacing: .02em;
    background: linear-gradient(90deg, #4f8cff, #a46bff 55%, #ff7aa8);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero { margin: 12vh 0 2rem 0; }
.hero h1 {
    font-size: 3rem; font-weight: 700; line-height: 1.1; margin: 0 0 .4rem 0;
    background: linear-gradient(90deg, #4f8cff, #a46bff 55%, #ff7aa8);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero p { color: #8e918f; font-size: 1.25rem; margin: 0; }

/* Сообщения */
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"],
[data-testid="chatAvatarIcon-user"], [data-testid="chatAvatarIcon-assistant"],
[data-testid="stChatMessageAvatarCustom"] { display: none !important; }

[data-testid="stChatMessage"] {
    width: fit-content; max-width: 82%; padding: .65rem 1rem; margin: .25rem 0;
    border-radius: 20px; gap: 0; overflow: visible !important; height: auto !important; max-height: none !important;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    margin-left: auto; background: linear-gradient(135deg, #3b6fe0, #6a4fe0);
    color: #fff; border-bottom-right-radius: 6px; box-shadow: 0 6px 22px rgba(80, 90, 230, .28);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]),
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
    margin-right: auto; background: rgba(30, 31, 36, .78); border: 1px solid rgba(255, 255, 255, .07);
    backdrop-filter: blur(10px); border-bottom-left-radius: 6px; max-width: 90%;
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { line-height: 1.6; margin-bottom: .3rem; }
[data-testid="stChatMessage"] p:last-child { margin-bottom: 0; }

/* Анимация «думает» */
.typing { display: inline-flex; align-items: center; gap: 6px; padding: .35rem .1rem; color: #8e918f; font-size: .95rem; }
.typing i { width: 8px; height: 8px; border-radius: 50%; background: #8e918f; display: inline-block;
            animation: bounce 1.2s infinite ease-in-out; }
.typing i:nth-child(2) { animation-delay: .18s; }
.typing i:nth-child(3) { animation-delay: .36s; }
@keyframes bounce { 0%, 60%, 100% { transform: translateY(0); opacity: .35; }
                    30% { transform: translateY(-6px); opacity: 1; } }

/* Текст целиком помещается в рамку, без прокрутки */
[data-testid="stChatMessage"] > div, [data-testid="stChatMessageContent"],
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"],
[data-testid="stChatMessage"] [data-testid="stVerticalBlock"] {
    overflow: visible !important; height: auto !important; max-height: none !important;
    min-width: 0; max-width: 100%;
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 {
    overflow-wrap: anywhere; word-break: break-word; white-space: normal;
}
[data-testid="stChatMessage"] pre, [data-testid="stChatMessage"] code {
    white-space: pre-wrap !important; word-break: break-word; overflow-wrap: anywhere;
}
[data-testid="stChatMessage"] pre { overflow: visible !important; max-height: none !important; }
[data-testid="stChatMessage"] table { display: block; overflow-x: auto; max-width: 100%; }

/* Выравнивание текста в пузыре */
[data-testid="stChatMessage"] { align-items: center !important; padding: .7rem 1.05rem !important; }
[data-testid="stChatMessage"] > :first-child:not([data-testid="stChatMessageContent"]) { display: none !important; }
[data-testid="stChatMessageContent"] { padding: 0 !important; margin: 0 !important; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"],
[data-testid="stChatMessage"] [data-testid="stElementContainer"] { margin: 0 !important; padding: 0 !important; }
[data-testid="stChatMessage"] [data-testid="stVerticalBlock"] { gap: 0 !important; }
[data-testid="stChatMessage"] p { margin: 0 0 .55rem 0 !important; line-height: 1.5 !important; }
[data-testid="stChatMessage"] p:last-child, [data-testid="stChatMessage"] li:last-child { margin-bottom: 0 !important; }

/* Плавное появление сообщений и текста */
@keyframes bubbleIn { from { opacity: 0; transform: translateY(14px) scale(.97); } to { opacity: 1; transform: none; } }
@keyframes softIn   { from { opacity: 0; filter: blur(6px); transform: translateY(5px); } to { opacity: 1; filter: blur(0); transform: none; } }
@keyframes cursorPulse { 0%, 100% { opacity: .25; transform: scale(.8); } 50% { opacity: 1; transform: scale(1); } }
[data-testid="stChatMessage"] { animation: bubbleIn .8s cubic-bezier(.22, .8, .25, 1) both; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] pre, [data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { animation: softIn 1.1s cubic-bezier(.22, .8, .25, 1) both; }
.cursor { display: inline-block; width: 9px; height: 9px; margin-left: 4px; border-radius: 50%;
          background: linear-gradient(135deg, #4f8cff, #a46bff); animation: cursorPulse 1s ease-in-out infinite; }
@media (prefers-reduced-motion: reduce) {
    [data-testid="stChatMessage"], [data-testid="stChatMessage"] * { animation: none !important; }
}

/* Цвет и вес текста */
[data-testid="stChatMessage"] { font-weight: 400; letter-spacing: .005em; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) p,
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) p,
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) li,
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) li { color: #d5d8dd; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { line-height: 1.65 !important; }

/* Код */
pre, code { font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace !important; }
[data-testid="stCodeBlock"], pre { border-radius: 14px !important; background: #0e0e0f !important; border: 1px solid #2a2b2d; }

/* Поле ввода */
[data-testid="stChatInput"] { background: rgba(30, 31, 36, .85); backdrop-filter: blur(10px); border-radius: 28px; border: 1px solid #2f3033; }
[data-testid="stChatInput"] textarea { color: #e3e3e3; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }

/* Подсказки */
div.stButton > button { transition: background .15s; }
.main div.stButton > button {
    text-align: left; border-radius: 16px; background: #1e1f20; border: 1px solid #2a2b2d;
    color: #c4c7c5; padding: .9rem 1rem; min-height: 4.2rem; width: 100%;
}
.main div.stButton > button:hover { background: #2b2c2f; border-color: #3a3c40; color: #fff; }

section[data-testid="stSidebar"] .stButton > button[kind="secondary"] { text-align: left; }
.hist-title { color: #8e918f; font-size: .85rem; margin: 1.2rem 0 .4rem .2rem; }

.main div.stButton > button[kind="secondary"], [data-testid="stPopover"] button { border-radius: 999px; }
[data-testid="stPopover"] > div > button { background: #1e1f20; border: 1px solid #2a2b2d; color: #e3e3e3; }
.hero { margin-top: 8vh; }

/* Верхняя панель */
.st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .4rem !important; align-items: center; }
.st-key-topbar [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }
.st-key-topbar [data-testid="stColumn"]:first-child { flex: 1.5 1 0 !important; }
.st-key-topbar div.stButton > button, .st-key-topbar [data-testid="stPopover"] > div > button {
    width: 100%; min-height: 2.4rem !important; padding: .3rem .6rem !important; text-align: center !important;
    border-radius: 999px !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: .92rem;
}
[data-testid="stPopoverBody"] div.stButton > button { width: 100%; min-height: 2.4rem; padding: .3rem .8rem; border-radius: 12px; text-align: left; }
.typing span { margin-left: .5rem; font-size: .9rem; }
.st-key-metahack { position: absolute; width: 0; height: 0; overflow: hidden; opacity: 0; pointer-events: none; }

/* Телефон */
@media (max-width: 640px) {
    .block-container { padding: .8rem .7rem 6.5rem !important; }
    .brand { font-size: 1.02rem; }
    .st-key-topbar div.stButton > button, .st-key-topbar [data-testid="stPopover"] > div > button { font-size: .85rem; padding: .3rem .35rem !important; }
    .hero { margin: 4vh 0 1.2rem 0 !important; }
    .hero h1 { font-size: 2rem; }
    .hero p { font-size: 1.05rem; }
    .main div.stButton > button { min-height: 3.2rem; padding: .7rem .9rem; }
    [data-testid="stChatMessage"] { max-width: 93% !important; padding: .6rem .9rem !important; border-radius: 18px; }
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { font-size: 1rem; }
    [data-testid="stChatInput"] textarea { font-size: 16px !important; }
    [data-testid="stBottom"] { padding-bottom: env(safe-area-inset-bottom, 0); }
}
div[data-testid="stButton"] > button,
button[kind="secondary"],
button[kind="primary"] {
    background-color: #18181b !important;
    color: #f4f4f5 !important;
    border: 1px solid #3f3f46 !important;
    border-radius: 14px !important;
    text-align: left !important;
}

div[data-testid="stButton"] > button:hover {
    background-color: #27272a !important;
    border-color: #71717a !important;
}

div[data-testid="stButton"] > button p,
div[data-testid="stButton"] > button span,
div[data-testid="stButton"] > button div {
    color: #f4f4f5 !important;
}

div[data-testid="stChatInput"] textarea,
div[data-testid="stChatInput"] > div {
    background-color: #18181b !important;
    color: #f4f4f5 !important;
    border-color: #3f3f46 !important;
}
</style>
""",
    unsafe_allow_html=True,
)


def _inject_head(html: str) -> None:
    try:
        holder = st.container(key="metahack")
    except TypeError:
        holder = st.container()
    with holder:
        if hasattr(st, "iframe"):
            st.iframe(html, height=1)
        else:
            components.html(html, height=0)


_inject_head(
    """
<script>
(function () {
  try {
    const d = window.parent.document;
    const meta = (name, content) => {
      let m = d.head.querySelector('meta[name="' + name + '"]');
      if (!m) { m = d.createElement('meta'); m.name = name; d.head.appendChild(m); }
      m.content = content;
    };
    const vp = d.head.querySelector('meta[name="viewport"]');
    if (vp) vp.content = 'width=device-width, initial-scale=1, viewport-fit=cover';
    meta('theme-color', '#0f1014');
    meta('mobile-web-app-capable', 'yes');
    meta('apple-mobile-web-app-capable', 'yes');
    meta('apple-mobile-web-app-title', 'SONNET AI');
    meta('apple-mobile-web-app-status-bar-style', 'black-translucent');
    meta('application-name', 'SONNET AI');
    if (!d.head.querySelector('link[rel="manifest"]')) {
      const icon = "data:image/svg+xml," + encodeURIComponent(
        "<svg xmlns='[http://www.w3.org/2000/svg](http://www.w3.org/2000/svg)' viewBox='0 0 512 512'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>" +
        "<stop offset='0' stop-color='#4f8cff'/><stop offset='.55' stop-color='#a46bff'/><stop offset='1' stop-color='#ff7aa8'/></linearGradient></defs>" +
        "<rect width='512' height='512' rx='112' fill='#0f1014'/><path d='M256 96l36 100 100 36-100 36-36 100-36-100-100-36 100-36z' fill='url(#g)'/></svg>");
      const manifest = {
        name: 'SONNET AI', short_name: 'SONNET AI', display: 'standalone',
        background_color: '#0f1014', theme_color: '#0f1014',
        start_url: window.parent.location.origin + '/',
        icons: [{ src: icon, sizes: 'any', type: 'image/svg+xml', purpose: 'any' }]
      };
      const l = d.createElement('link'); l.rel = 'manifest';
      l.href = 'data:application/manifest+json,' + encodeURIComponent(JSON.stringify(manifest));
      d.head.appendChild(l);
      const a = d.createElement('link'); a.rel = 'apple-touch-icon'; a.href = icon; d.head.appendChild(a);
    }
  } catch (e) {}
})();
</script>
""",
)

# ---------- Конфигурация API ----------
def get_secret_or_env(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def get_client() -> OpenAI | None:
    api_key = get_secret_or_env("API_KEY") or get_secret_or_env("OPENAI_API_KEY")
    base_url = get_secret_or_env("BASE_URL", DEFAULT_BASE_URL)
    if not api_key:
        return None
    if base_url:
        return OpenAI(api_key=api_key, base_url=base_url)
    return OpenAI(api_key=api_key)


# ---------- Хранение чатов ----------
def load_chats() -> dict:
    try:
        data = json.loads(CHATS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_chats() -> None:
    try:
        CHATS_FILE.write_text(
            json.dumps(st.session_state.chats, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def new_chat() -> None:
    st.session_state.chat_id = None
    st.session_state.history = []


if "chats" not in st.session_state:
    st.session_state.chats = load_chats()
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None
if "history" not in st.session_state:
    st.session_state.history = []
if "model" not in st.session_state:
    st.session_state.model = DEFAULT_MODEL
if "web_on" not in st.session_state:
    st.session_state.web_on = True


# ---------- Инструменты: время, погода, поиск ----------
MONTHS_RU = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]
WEEKDAYS_RU = [
    "понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье",
]


def now_local() -> dt.datetime:
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(TZ_NAME))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=4)))


def now_text() -> str:
    n = now_local()
    return f"{WEEKDAYS_RU[n.weekday()]}, {n.day} {MONTHS_RU[n.month - 1]} {n.year} года, {n:%H:%M} ({TZ_LABEL})"


def system_prompt() -> str:
    return (
        SYSTEM_PROMPT
        + "\n\n"
        + ACCURACY_RULES
        + f"\n\nТЕКУЩИЕ ДАТА И ВРЕМЯ: {now_text()}. Это точные текущие дата и время. "
        "Для любых вопросов о времени и дате используй только их, сам время не угадывай."
    )


WMO = {
    0: "ясно", 1: "преимущественно ясно", 2: "переменная облачность", 3: "пасмурно",
    45: "туман", 48: "изморозь", 51: "слабая морось", 53: "морось", 55: "сильная морось",
    56: "ледяная морось", 57: "сильная ледяная морось", 61: "слабый дождь", 63: "дождь",
    65: "сильный дождь", 66: "ледяной дождь", 67: "сильный ледяной дождь", 71: "слабый снег",
    73: "снег", 75: "сильный снег", 77: "снежные зёрна", 80: "слабый ливень", 81: "ливень",
    82: "сильный ливень", 85: "снегопад", 86: "сильный снегопад", 95: "гроза",
    96: "гроза с градом", 99: "сильная гроза с градом",
}

WEATHER_RE = re.compile(r"погод|градус|прогноз|температур|hava\b|havas|weather|forecast|temperature", re.I)
CREATIVE_RE = re.compile(
    r"^\s*(напиши|сделай|создай|придумай|переведи|исправь|перепиши|сочини|write|create|make|translate|yaz|düzəlt|tərcümə)",
    re.I,
)
CHITCHAT_RE = re.compile(
    r"как дела|как ты|как жизнь|привет|спасибо|nə var|necəsən|salam|how are you|hello|thanks",
    re.I,
)
QUESTION_RE = re.compile(
    r"\?|^\s*(кто|что|где|когда|сколько|почему|зачем|какой|какая|какое|какие|как|чей|qaç|nə|kim|harada|necə|niyə|"
    r"who|what|where|when|why|how|which)\b",
    re.I,
)
FRESH_RE = re.compile(
    r"курс|новост|сегодня|сейчас|текущ|последн|актуальн|цена|стоимост|президент|премьер|чемпион|счёт|результат|"
    r"матч|выбор|bu gün|indi|xəbər|qiymət|kurs|news|today|latest|price|current|score|champion",
    re.I,
)
NEWS_RE = re.compile(r"новост|сегодня|последн|xəbər|bu gün|news|today|latest", re.I)


def needs_search(text: str) -> bool:
    if len(text) > 400 or CREATIVE_RE.search(text) or CHITCHAT_RE.search(text):
        return False
    return bool(QUESTION_RE.search(text) or FRESH_RE.search(text))


def extract_city(text: str) -> str:
    client = get_client()
    if not client:
        return "Baku"
    try:
        resp = client.chat.completions.create(
            model=st.session_state.model,
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Из вопроса о погоде выдели название города и напиши его ОДНИМ словом в именительном "
                        "падеже на английском (например: Baku, Moscow, Istanbul). Если города нет — напиши Baku. "
                        "Только слово, без пояснений.\n\nВопрос: " + text
                    ),
                }
            ],
            temperature=0,
            max_tokens=16,
        )
        raw = (resp.choices[0].message.content or "").strip().split("\n")[0]
        city = re.sub(r"[^A-Za-zА-Яа-яЁёƏəıİÖöÜüÇçŞşĞğ\- ]", "", raw).strip()
        return city or "Baku"
    except Exception:
        return "Baku"


def get_weather(city: str) -> str | None:
    geo = requests.get(
        "[https://geocoding-api.open-meteo.com/v1/search](https://geocoding-api.open-meteo.com/v1/search)",
        params={"name": city, "count": 1, "language": "ru"},
        timeout=8,
    ).json()
    if not geo.get("results"):
        return None
    loc = geo["results"][0]
    forecast = requests.get(
        "[https://api.open-meteo.com/v1/forecast](https://api.open-meteo.com/v1/forecast)",
        params={
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "timezone": "auto",
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
            "forecast_days": 3,
            "wind_speed_unit": "ms",
        },
        timeout=8,
    ).json()
    c = forecast["current"]
    d = forecast["daily"]
    place = f'{loc.get("name", city)}, {loc.get("country", "")}'.strip(", ")
    lines = [
        f"Погода: {place}. Местное время там: {c['time'].replace('T', ' ')}.",
        f"Сейчас: {round(c['temperature_2m'])}°C (ощущается как {round(c['apparent_temperature'])}°C), "
        f"{WMO.get(c['weather_code'], 'без описания')}, влажность {c['relative_humidity_2m']}%, "
        f"ветер {c['wind_speed_10m']} м/с, осадки {c['precipitation']} мм.",
    ]
    for i, day_name in enumerate(["Сегодня", "Завтра", "Послезавтра"]):
        lines.append(
            f"{day_name}: от {round(d['temperature_2m_min'][i])}°C до {round(d['temperature_2m_max'][i])}°C, "
            f"{WMO.get(d['weather_code'][i], '')}, вероятность осадков до {d['precipitation_probability_max'][i]}%."
        )
    return "\n".join(lines)


def web_search(query: str, n: int = 5) -> tuple[list[dict], str | None]:
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            return [], "not_installed"
    try:
        results = []
        ddgs_client = DDGS()
        if NEWS_RE.search(query):
            try:
                results += list(ddgs_client.news(query, max_results=4))
            except Exception:
                pass
        results += list(ddgs_client.text(query, max_results=n))
        out = []
        for r in results:
            url = r.get("href") or r.get("url") or ""
            out.append({
                "title": r.get("title", ""),
                "body": r.get("body", ""),
                "url": url,
                "date": r.get("date", ""),
            })
        return out, (None if out else "empty")
    except Exception:
        return [], "failed"


def domain(url: str) -> str:
    return urlparse(url).netloc.replace("www.", "") or url


def build_messages(history: list[dict], status) -> tuple[list[dict], list[tuple[str, str]], str]:
    user_text = history[-1]["content"]
    ctx, sources, hint = "", [], ""

    if st.session_state.get("web_on", True):
        if WEATHER_RE.search(user_text):
            status("Узнаю погоду")
            try:
                ctx = get_weather(extract_city(user_text)) or ""
            except Exception:
                ctx = ""
            if ctx:
                sources = [("Open-Meteo", "[https://open-meteo.com/](https://open-meteo.com/)")]
            else:
                hint = "failed"
        elif needs_search(user_text):
            status("Проверяю в интернете")
            query = user_text
            if len(user_text) < 25 and len(history) >= 3:
                query = history[-3]["content"] + " " + user_text
            results, err = web_search(query[:250])
            if results:
                ctx = "\n".join(
                    f"{i}. {r['title']} — {r['body'][:350]} ({domain(r['url'])}{', ' + r['date'] if r['date'] else ''})"
                    for i, r in enumerate(results, 1)
                )
                seen = set()
                for r in results:
                    d = domain(r["url"])
                    if r["url"] and d not in seen and len(sources) < 3:
                        seen.add(d)
                        sources.append((d, r["url"]))
            else:
                hint = err or "failed"

    content = user_text
    if ctx:
        content += (
            "\n\n---\n[СПРАВОЧНЫЕ ДАННЫЕ — получены только что, они точнее твоей памяти]\n"
            + ctx
            + "\n---\n"
            "Правила: отвечай, опираясь ТОЛЬКО на эти данные. Не добавляй цифр и фактов, которых в них нет. "
            "Если данных недостаточно или они противоречат друг другу — честно скажи об этом. "
            "Числа (температуру, даты, цены) называй точно так, как в данных. "
            "Отвечай сразу по существу и на языке вопроса."
        )
    elif hint:
        content += (
            "\n\n[Проверить это в интернете не удалось. Если вопрос про свежие или точные факты — честно скажи, "
            "что не можешь это проверить, и не выдумывай. Если это общеизвестный факт — ответь, но укажи, если не уверен.]"
        )

    messages = [{"role": "system", "content": system_prompt()}] + history[:-1] + [{"role": "user", "content": content}]
    return messages, sources, hint


def stream_reply(messages: list[dict]):
    client = get_client()
    if not client:
        raise RuntimeError(
            "Не найден API-ключ. Добавьте `API_KEY` в `st.secrets` (в настройках приложения) или в переменные окружения."
        )
    stream = client.chat.completions.create(
        model=st.session_state.model,
        messages=messages,
        stream=True,
        temperature=GEN_OPTIONS["temperature"],
        top_p=GEN_OPTIONS["top_p"],
        max_tokens=GEN_OPTIONS["max_tokens"],
    )
    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        piece = getattr(delta, "content", None) if delta else None
        if piece:
            yield piece


def lan_ip() -> str | None:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        return None


def persist(title_hint: str | None = None) -> None:
    if st.session_state.chat_id is None:
        st.session_state.chat_id = uuid.uuid4().hex[:10]
    cid = st.session_state.chat_id
    old = st.session_state.chats.get(cid, {})
    title = old.get("title") or (title_hint or "Новый чат").strip()[:40] or "Новый чат"
    st.session_state.chats[cid] = {
        "title": title,
        "ts": time.time(),
        "history": st.session_state.history,
    }
    save_chats()


# ---------- Верхняя панель ----------
try:
    topbox = st.container(key="topbar")
except TypeError:
    topbox = st.container()

with topbox:
    top = st.columns([2.2, 1.5, 1.7, 1.0])
    top[0].markdown(f'<div class="brand">✨ {APP_NAME}</div>', unsafe_allow_html=True)

    if top[1].button("＋ Новый", key="new"):
        new_chat()
        st.rerun()

    with top[2].popover("📜 История"):
        if not st.session_state.chats:
            st.caption("Пока пусто. Начните разговор — он сохранится здесь.")
        for cid, chat in sorted(
            st.session_state.chats.items(), key=lambda kv: kv[1].get("ts", 0), reverse=True
        ):
            c1, c2 = st.columns([5, 1])
            label = ("● " if cid == st.session_state.chat_id else "") + chat.get("title", "Чат")
            if c1.button(label, key=f"open_{cid}"):
                st.session_state.chat_id = cid
                st.session_state.history = list(chat.get("history", []))
                st.rerun()
            if c2.button("✕", key=f"del_{cid}", help="Удалить чат"):
                st.session_state.chats.pop(cid, None)
                save_chats()
                if st.session_state.chat_id == cid:
                    new_chat()
                st.rerun()

    with top[3].popover("⚙️"):
        st.toggle(
            "🌐 Проверять факты в интернете",
            key="web_on",
            help="Погода, новости и факты берутся из интернета, а не из памяти модели.",
        )
        models = list(AVAILABLE_MODELS)
        if st.session_state.model not in models:
            models.insert(0, st.session_state.model)
        idx = models.index(st.session_state.model)
        st.session_state.model = st.selectbox("Модель", models, index=idx)
        ip = lan_ip()
        if ip:
            port = st.get_option("server.port") or 8501
            st.caption("📱 Открыть на телефоне (тот же Wi-Fi):")
            st.code(f"http://{ip}:{port}", language=None)
        st.caption("Генерация работает через облачный API. Интернет нужен для поиска и погоды.")

# ---------- Приветствие ----------
pending = None
if not st.session_state.history:
    hero = st.container()
    with hero:
        st.markdown(
            f"""<div class="hero"><h1>Привет, я {APP_NAME}</h1>
            <p>Чем могу помочь сегодня?</p></div>""",
            unsafe_allow_html=True,
        )
        cols = st.columns(2)
        for i, text in enumerate(SUGGESTIONS):
            if cols[i % 2].button(text, key=f"sug{i}"):
                pending = text
else:
    hero = None

# ---------- История ----------
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"], unsafe_allow_html=(msg["role"] == "assistant"))

# ---------- Ввод ----------
def cursor_html(text: str) -> str:
    return "" if text.count("```") % 2 else ' <span class="cursor"></span>'


def thinking(label: str = "") -> str:
    extra = f"<span>{label}…</span>" if label else ""
    return f'<div class="typing"><i></i><i></i><i></i>{extra}</div>'


user_input = st.chat_input(f"Напишите сообщение для {APP_NAME}…") or pending

if user_input:
    if hero is not None:
        hero.empty()
    st.session_state.history.append({"role": "user", "content": user_input})
    persist(title_hint=user_input)
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        box = st.empty()

        def status(label: str = "") -> None:
            box.markdown(thinking(label), unsafe_allow_html=True)

        status()
        reply = ""
        try:
            messages, sources, _hint = build_messages(st.session_state.history, status)
            status()
            for piece in stream_reply(messages):
                n = len(piece)
                steps = min(n, 5)
                base = reply
                for i in range(1, steps + 1):
                    shown = base + piece[: -(-n * i // steps)]
                    box.markdown(shown + cursor_html(shown), unsafe_allow_html=True)
                    if steps > 1 and i < steps:
                        time.sleep(0.01)
                reply += piece

            if sources and reply.strip():
                links = " · ".join(f"[{d}]({u})" for d, u in sources)
                reply += f"\n\n<sub>Источники: {links}</sub>"

            box.markdown(reply, unsafe_allow_html=True)
            if reply.strip():
                st.session_state.history.append({"role": "assistant", "content": reply})
                persist(title_hint=user_input)
        except Exception as exc:
            err_msg = f"⚠️ Ошибка: {exc}"
            box.markdown(err_msg)
            st.session_state.history.append({"role": "assistant", "content": err_msg})
            persist(title_hint=user_input)
