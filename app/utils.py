"""Вспомогательные функции: форматирование, QR-коды, работа со временем."""

from __future__ import annotations

import html
import io
from datetime import datetime, timedelta
from typing import Iterable

from app.db import from_iso, utcnow

MONTHS_RU = {
    1: "янв", 2: "фев", 3: "мар", 4: "апр", 5: "мая", 6: "июн",
    7: "июл", 8: "авг", 9: "сен", 10: "окт", 11: "ноя", 12: "дек",
}

STATUS_RU = {
    "pending": "⏳ ожидает оплаты",
    "paid": "✅ оплачен",
    "canceled": "❌ отменён",
    "refunded": "↩️ возврат",
    "active": "🟢 активна",
    "expired": "🔴 истекла",
    "disabled": "⚪️ отключена",
}

METHOD_RU = {
    "yookassa": "карта/СБП (ЮKassa)",
    "manual": "вручную",
}


def esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""))


def fmt_dt(value: str | datetime | None) -> str:
    if value is None:
        return "—"
    moment = from_iso(value) if isinstance(value, str) else value
    return f"{moment.day:02d} {MONTHS_RU[moment.month]} {moment.year}"


def fmt_dt_full(value: str | datetime | None) -> str:
    if value is None:
        return "—"
    moment = from_iso(value) if isinstance(value, str) else value
    return f"{moment.day:02d} {MONTHS_RU[moment.month]} {moment.year}, {moment:%H:%M} МСК".replace(
        "МСК", "UTC"
    )


def human_left(value: str | datetime | None) -> str:
    if value is None:
        return "—"
    moment = from_iso(value) if isinstance(value, str) else value
    delta = moment - utcnow()
    total_seconds = int(delta.total_seconds())
    if total_seconds <= 0:
        return "истёк"
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = -(-rem // 60)  # округление вверх: «23 ч. 59 мин.» вместо «23 ч. 58 мин.»
    if minutes == 60:
        hours, minutes = hours + 1, 0
    if hours == 24:
        days, hours = days + 1, 0
    if days:
        return f"{days} д. {hours} ч."
    if hours:
        return f"{hours} ч. {minutes} мин."
    return f"{minutes} мин."


def human_bytes(size: int) -> str:
    step = 1024.0
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < step or unit == "ТБ":
            return f"{value:.0f} {unit}" if unit == "Б" else f"{value:.2f} {unit}"
        value /= step
    return f"{value:.2f} ТБ"


def human_gb(gb: int) -> str:
    return "безлимит" if not gb else f"{gb} ГБ"


def price(value: int, currency: str = "₽") -> str:
    return f"{value:,} {currency}".replace(",", " ")


def make_qr_png(data: str) -> bytes | None:
    """QR-код конфигурации в PNG. Тихо возвращает None, если qrcode не установлен."""
    try:
        import qrcode  # type: ignore
    except Exception:  # pragma: no cover
        return None
    img = qrcode.make(data, box_size=8, border=2)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def pick_link(sub_row) -> str:
    """Лучшая ссылка для выдачи клиенту: подписка, иначе прямой конфиг."""
    sub_url = sub_row["sub_url"] if "sub_url" in sub_row.keys() else None
    return sub_url or (sub_row["vpn_key"] or "")


_HOWTO_TITLE = "📲 <b>Как подключиться</b>"

HOWTO_BUY_HINT = "Сначала приобретите пробный период или купите подписку."

# Клиенты со ссылками прям на официальные источники: Play Store для v2rayNG и
# NekoBox/NekoRay (репозитории заархивированы) больше не подходят.
_CLIENTS_LIST = (
    "• ⭐ <b>Рекомендуем: <a href=\"https://happ.info/\">Happ</a></b> — iOS, Android, Windows, macOS и Linux\n"
    "• Android: <a href=\"https://github.com/2dust/v2rayNG/releases/latest\">v2rayNG</a>, "
    "<a href=\"https://play.google.com/store/apps/details?id=app.hiddify.com\">Hiddify</a>\n"
    "• iOS: <a href=\"https://apps.apple.com/us/app/streisand/id6450534064\">Streisand</a>, "
    "<a href=\"https://apps.apple.com/us/app/shadowrocket/id932747118\">Shadowrocket</a>\n"
    "• Windows / macOS / Linux: "
    "<a href=\"https://github.com/hiddify/hiddify-app/releases/latest\">Hiddify</a>"
)


def apps_instructions(link: str, sub_url: str | None, devices: int) -> str:
    """Инструкция «как подключиться» по готовой подписке."""
    best = sub_url or link
    return (
        f"{_HOWTO_TITLE}\n\n"
        f"<b>1.</b> Скопируйте ссылку:\n<code>{esc(best)}</code>\n\n"
        "<b>2.</b> Установите приложение:\n"
        f"{_CLIENTS_LIST}\n\n"
        "<b>3.</b> В приложении выберите «Импорт из буфера обмена» (или «Добавить по ссылке»).\n"
        "<b>4.</b> Нажмите «Подключиться» и проверьте доступ к сайтам.\n\n"
        f"👥 Лимит устройств по тарифу: <b>{devices}</b>\n"
        "🔁 Ссылку можно использовать на всех своих устройствах (в рамках лимита)."
    )


def apps_instructions_no_sub() -> str:
    """Та же инструкция для главного меню, когда подписки ещё нет.

    Приложение можно поставить заранее — ссылка появится в «🔑 Моя подписка»
    сразу после оплаты.
    """
    return (
        f"{_HOWTO_TITLE}\n\n"
        f"{HOWTO_BUY_HINT}\n\n"
        "<b>1.</b> Установите приложение:\n"
        f"{_CLIENTS_LIST}\n\n"
        "<b>2.</b> После оплаты скопируйте ссылку в «🔑 Моя подписка» и импортируйте её в приложение.\n"
        "<b>3.</b> Нажмите «Подключиться» и проверьте доступ к сайтам.\n\n"
        "🔁 Ссылку можно использовать на всех своих устройствах (в рамках лимита тарифа)."
    )


def now_plus(days: int) -> datetime:
    return utcnow() + timedelta(days=days)


def time_left_hours(value: str | datetime) -> float:
    moment = from_iso(value) if isinstance(value, str) else value
    return (moment - utcnow()).total_seconds() / 3600


def chunks(items: Iterable, size: int):
    batch: list = []
    for item in items:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch
