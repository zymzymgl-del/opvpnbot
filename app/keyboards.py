"""Клавиатуры бота: главное меню, покупка, профиль, поддержка, админ-панель."""

from __future__ import annotations

from typing import Iterable, Sequence

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import is_absolute_url
from app.utils import human_gb, human_left, price

BTN_BUY = "🛒 Купить VPN"
BTN_MY_KEYS = "🔑 Моя подписка"
BTN_HOWTO = "📲 Как подключиться"
BTN_PROFILE = "👤 Профиль"
BTN_REF = "🤝 Пригласить друга"
BTN_SUPPORT = "🆘 Поддержка"
BTN_TRIAL = "🎁 Пробный период"
BTN_HELP = "ℹ️ Помощь"
BTN_ADMIN = "⚙️ Админка"

MAIN_MENU_TEXT = "🏠 <b>Главное меню</b>\n\nВыберите раздел:"


def main_menu(is_admin: bool = False, trial_available: bool = False) -> InlineKeyboardMarkup:
    """Главное меню — полностью на инлайн-кнопках (callback_data).

    ``trial_available`` — показывать ли кнопку пробного периода: она скрывается,
    если триал выключен в настройках или уже был активирован пользователем.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text=BTN_BUY, callback_data="menu:buy")
    builder.button(text=BTN_MY_KEYS, callback_data="menu:keys")
    builder.button(text=BTN_PROFILE, callback_data="menu:profile")
    builder.button(text=BTN_SUPPORT, callback_data="menu:support")
    if trial_available:
        builder.button(text=BTN_TRIAL, callback_data="menu:trial")
    builder.button(text=BTN_HELP, callback_data="menu:help")
    if is_admin:
        builder.button(text=BTN_ADMIN, callback_data="adm:panel")
    builder.adjust(2)
    # Дубль кнопки из карточки подписки: отдельной строкой внизу, чтобы инструкция
    # была под рукой сразу на старте, ещё до покупки.
    builder.row(InlineKeyboardButton(text=BTN_HOWTO, callback_data="menu:howto"))
    return builder.as_markup()


def cancel_kb(callback: str = "menu:main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Отмена", callback_data=callback)]])


def back_kb(callback: str = "menu:main", label: str = "◀️ В меню") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label, callback_data=callback)]])


def plans_kb(plans: Sequence, currency: str = "₽", prefix: str = "buy") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for plan in plans:
        details = f"{plan['days']} дн · {human_gb(plan['traffic_gb'])}"
        builder.button(
            text=f"{plan['title']} — {plan['devices']} устр. — {price(plan['price'], currency)} ({details})",
            callback_data=f"{prefix}:{plan['code']}",
        )
    builder.button(text="◀️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def switch_plans_kb(plans: Sequence, currency: str = "₽", order_id: int | None = None) -> InlineKeyboardMarkup:
    """Список тарифов в режиме смены тарифа внутри уже открытого заказа."""
    builder = InlineKeyboardBuilder()
    for plan in plans:
        details = f"{plan['days']} дн · {human_gb(plan['traffic_gb'])}"
        builder.button(
            text=f"{plan['title']} — {plan['devices']} устр. — {price(plan['price'], currency)} ({details})",
            callback_data=f"switch:{plan['code']}",
        )
    if order_id is not None:
        builder.button(text="◀️ Назад к заказу", callback_data=f"order:show:{order_id}")
    builder.adjust(1)
    return builder.as_markup()


def payment_methods_kb(available: Iterable[str], order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for method in available:
        if method == "yookassa":
            builder.button(text="💳 Карта / СБП", callback_data=f"pay:yookassa:{order_id}")
        elif method == "manual":
            builder.button(text="🧾 Оплачу вручную", callback_data=f"pay:manual:{order_id}")
    builder.button(text="🎟 Промокод", callback_data=f"promo:order:{order_id}")
    builder.button(text="🔁 Сменить тариф", callback_data=f"order:plans:{order_id}")
    builder.button(text="❌ Отменить заказ", callback_data=f"order:cancel:{order_id}")
    builder.adjust(1)
    return builder.as_markup()


def profile_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📜 История заказов", callback_data="orders:history")
    builder.button(text="◀️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def subscription_kb(sub_id: int, sub_url: str | None, vpn_key: str,
                    status: str = "active") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    # Для удалённых/отключённых подписок конфиг не выдаём: только статус и продление.
    if status not in ("disabled", "deleted"):
        # Кнопку-ссылку ставим ТОЛЬКО для абсолютного URL: относительный путь
        # (например /hvpa9knwot91fkxb/subId — XUI_SUB_BASE задан без хоста)
        # Telegram отклоняет, и тогда не уходит вся карточка целиком.
        if sub_url and is_absolute_url(sub_url):
            builder.button(text="📄 Ссылка подписки", url=sub_url)
        builder.button(text="🔗 Скопировать ссылку", callback_data=f"sub:copy:{sub_id}")
        builder.button(text="📷 QR-код", callback_data=f"sub:qr:{sub_id}")
        builder.button(text="📲 Как подключиться", callback_data=f"sub:howto:{sub_id}")
    builder.button(text="🔄 Продлить", callback_data=f"sub:renew:{sub_id}")
    # Внешней кнопки «🆘 Не работает» (ссылка на аккаунт поддержки в Telegram)
    # здесь нет: поддержка ведётся в боте, на своём экране «🆘 Поддержка».
    builder.button(text="◀️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def keys_kb(subs: Sequence) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for sub in subs:
        # Удалённые админом (disabled) подписки клиенту не показываем:
        # кнопка «🔴 … до <дата>» с остатком срока вводит в заблуждение.
        if sub["status"] == "disabled":
            continue
        state = "🟢" if sub["status"] == "active" else "🔴"
        builder.button(text=f"{state} {sub['plan_code']} · до {sub['expires_at'][:10]}",
                       callback_data=f"sub:view:{sub['id']}")
    builder.button(text="◀️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def checkout_kb(confirmation_url: str, order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💳 Перейти к оплате", url=confirmation_url)
    builder.button(text="🔄 Проверить оплату", callback_data=f"pay:check:{order_id}")
    builder.button(text="❌ Отменить заказ", callback_data=f"order:cancel:{order_id}")
    builder.adjust(1)
    return builder.as_markup()


def support_kb(has_open_ticket: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✍️ Новое обращение" if not has_open_ticket else "💬 Продолжить обращение",
                   callback_data="support:new")
    # Внешней кнопки «✈️ Написать в Telegram» (ссылка на аккаунт поддержки) нет:
    # поддержка ведётся в этом же чате — обращениями в боте.
    builder.button(text="📖 FAQ", callback_data="support:faq")
    builder.button(text="◀️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def admin_kb(stats: dict, tickets_open: int = 0) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    slots = [
        ("💰 Заказы", "adm:orders", stats.get("orders_pending", 0)),
        ("👥 Пользователи", "adm:users", 0),
        ("🔗 QR для клиента", "adm:claim", 0),
        ("🎟 Промокоды", "adm:promos", 0),
        ("📢 Рассылка", "adm:broadcast", 0),
        ("🧾 Тикеты", "adm:tickets", tickets_open),
        ("🎛 Настройки", "adm:settings", 0),
        ("📊 Статистика", "adm:stats", 0),
        ("💾 Бэкап базы", "adm:backup", 0),
        ("🧪 Проверить панель", "adm:paneltest", 0),
        ("🔧 Обслуживание", "adm:svc", 0),
    ]
    for text, data, badge in slots:
        if badge:
            text = f"{text} ({badge})"
        builder.button(text=text, callback_data=data)
    builder.button(text="🏠 В меню", callback_data="menu:main")
    builder.adjust(2)
    return builder.as_markup()


def admin_service_kb() -> InlineKeyboardMarkup:
    """Раздел «Обслуживание»: перезапуск бота и ядра Xray (с подтверждением)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Перезапустить бота", callback_data="adm:svc:ask:bot")
    builder.button(text="♻️ Перезапустить Xray", callback_data="adm:svc:ask:xray")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(1)
    return builder.as_markup()


def confirm_kb(yes_data: str, no_data: str = "adm:svc",
               yes_label: str = "✅ Да, перезапустить", no_label: str = "✖️ Отмена") -> InlineKeyboardMarkup:
    """Клавиатура подтверждения опасного действия (двухшаговое подтверждение)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=yes_label, callback_data=yes_data)],
        [InlineKeyboardButton(text=no_label, callback_data=no_data)],
    ])


def admin_order_kb(order_id: int, *, needs_regrant: bool = False) -> InlineKeyboardMarkup:
    """Кнопки заказа в админке.

    ``needs_regrant=True`` — заказ УЖЕ оплачен, но выдача не удалась: вместо
    «подтвердить/отклонить» показываем повтор выдачи (отклонять тут нечего —
    деньги получены, нужно выдать доступ).
    """
    builder = InlineKeyboardBuilder()
    if needs_regrant:
        builder.button(text="🔁 Выдать снова", callback_data=f"adm:order:regrant:{order_id}")
        builder.button(text="◀️ Назад", callback_data="adm:panel")
        builder.adjust(1)
        return builder.as_markup()
    builder.button(text="✅ Подтвердить оплату", callback_data=f"adm:order:approve:{order_id}")
    builder.button(text="❌ Отклонить", callback_data=f"adm:order:reject:{order_id}")
    builder.adjust(2)
    return builder.as_markup()


def admin_ticket_kb(ticket_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✉️ Ответить", callback_data=f"adm:ticket:reply:{ticket_id}")
    builder.button(text="✅ Закрыть", callback_data=f"adm:ticket:close:{ticket_id}")
    builder.adjust(2)
    return builder.as_markup()


def admin_users_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if total_pages > 1:
        if page > 0:
            builder.button(text="◀️", callback_data=f"adm:users:page:{page - 1}")
        builder.button(text=f"{page + 1}/{total_pages}", callback_data="noop")
        if page < total_pages - 1:
            builder.button(text="▶️", callback_data=f"adm:users:page:{page + 1}")
    builder.button(text="🔍 Найти по ID", callback_data="adm:users:find")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(3, 1, 1)
    return builder.as_markup()


def admin_user_kb(user_id: int, is_banned: bool,
                  reissue_sub_id: int | None = None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✉️ Написать", callback_data=f"adm:user:msg:{user_id}")
    builder.button(text="🎁 Выдать подписку", callback_data=f"adm:user:grant:{user_id}")
    if reissue_sub_id:
        # Перевыдача конфигов — в отдельном окне (adm:user:subs), чтобы не плодить кнопки.
        builder.button(text="♻️ Перевыдать конфиги", callback_data=f"adm:user:subs:{user_id}")
    builder.button(text="🔓 Разблокировать" if is_banned else "🚫 Заблокировать",
                   callback_data=f"adm:user:{'unban' if is_banned else 'ban'}:{user_id}")
    builder.button(text="🗑 Удалить устройства", callback_data=f"adm:user:wipe:{user_id}")
    builder.button(text="◀️ К списку пользователей", callback_data="adm:users:page:0")
    builder.adjust(1)
    return builder.as_markup()


def admin_subs_reissue_kb(user_id: int, subs: Sequence) -> InlineKeyboardMarkup:
    """Список подписок пользователя с кнопкой «♻️ Перевыдать» для каждой (админка)."""
    builder = InlineKeyboardBuilder()
    for sub in subs[:10]:
        status = {"active": "🟢", "expired": "⌛️", "disabled": "🚫"}.get(sub["status"], "•")
        builder.button(
            text=f"♻️ #{sub['id']} · {sub['plan_code']} · {status} {human_left(sub['expires_at'])}",
            callback_data=f"adm:reissue:{sub['id']}",
        )
    builder.button(text="◀️ Назад", callback_data=f"adm:user:card:{user_id}")
    builder.adjust(1)
    return builder.as_markup()


def admin_promos_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Создать промокод", callback_data="adm:promo:new")
    builder.button(text="📋 Список промокодов", callback_data="adm:promo:list")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(1)
    return builder.as_markup()


def plans_admin_kb(plans: Sequence) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for plan in plans:
        state = "🟢" if plan["is_active"] else "🔴"
        builder.button(text=f"{state} {plan['title']} — {plan['price']}₽ / {plan['days']} дн.",
                       callback_data=f"adm:plan:{plan['code']}")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(1)
    return builder.as_markup()


def plan_edit_kb(code: str, is_active: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏷 Название", callback_data=f"adm:plan:title:{code}")
    builder.button(text="💵 Цена", callback_data=f"adm:plan:price:{code}")
    builder.button(text="📅 Дней", callback_data=f"adm:plan:days:{code}")
    builder.button(text="📶 Трафик", callback_data=f"adm:plan:traffic:{code}")
    builder.button(text="👥 Устройств", callback_data=f"adm:plan:devices:{code}")
    builder.button(text="🔴 Скрыть" if is_active else "🟢 Показать",
                   callback_data=f"adm:plan:toggle:{code}")
    builder.button(text="◀️ К тарифам", callback_data="adm:settings:plans")
    builder.adjust(1, 2, 2, 1, 1)
    return builder.as_markup()


def broadcast_audience_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👥 Всем", callback_data="adm:bcast:all")
    builder.button(text="🟢 С активной подпиской", callback_data="adm:bcast:subscribers")
    builder.button(text="⚪️ Без подписки", callback_data="adm:bcast:no_subscription")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(1)
    return builder.as_markup()


def settings_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📦 Тарифы", callback_data="adm:settings:plans")
    builder.button(text="⚙️ Тариф пробного периода", callback_data="adm:settings:trial")
    builder.button(text="◀️ Назад", callback_data="adm:panel")
    builder.adjust(1)
    return builder.as_markup()


def subscription_check_kb(channels: tuple[str, ...]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for idx, channel in enumerate(channels):
        if channel.startswith("https://") or channel.startswith("http://"):
            builder.button(text=f"📢 Канал {idx + 1}", url=channel)
        else:
            username = channel.lstrip("@")
            builder.button(text=f"📢 Канал {idx + 1}", url=f"https://t.me/{username}")
    builder.button(text="✅ Я подписался", callback_data="check:subscription")
    builder.adjust(1)
    return builder.as_markup()


def webapp_kb(url: str, label: str = "🌐 Открыть кабинет") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=label, web_app=WebAppInfo(url=url))]]
    )
