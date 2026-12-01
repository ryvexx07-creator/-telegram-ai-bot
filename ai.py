"""AI moduli: Claude bilan suhbat. O'yinlardan butunlay alohida."""
import logging
import os

from anthropic import AsyncAnthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
MAX_HISTORY = 10

SYSTEM_PROMPT = (
    "Sen Telegram'dagi do'stona yordamchi botsan. Foydalanuvchi qaysi tilda "
    "yozsa, o'sha tilda (asosan o'zbekcha) qisqa va aniq javob ber."
)

_client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
_history: dict[int, list] = {}  # user_id -> suhbat tarixi


def clear_history(user_id: int) -> None:
    _history.pop(user_id, None)


async def ask_ai(user_id: int, text: str) -> str:
    """Foydalanuvchi xabariga AI javobini qaytaradi."""
    msgs = _history.setdefault(user_id, [])
    msgs.append({"role": "user", "content": text})
    del msgs[:-MAX_HISTORY]
    try:
        resp = await _client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=msgs,
        )
        reply = "".join(b.text for b in resp.content if b.type == "text")
    except Exception:
        logging.exception("AI xatosi")
        msgs.pop()
        return "Kechirasiz, hozir AI javob bera olmadi. Keyinroq urinib ko'ring."
    msgs.append({"role": "assistant", "content": reply})
    return reply[:4096]
