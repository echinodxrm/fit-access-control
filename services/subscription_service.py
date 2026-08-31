from datetime import datetime, timedelta
import database as db


# =========================
# ⚙️ НАСТРОЙКИ
# =========================

DAYS_WARNING = 2       # за сколько дней предупреждать
VISITS_WARNING = 2     # когда мало посещений


# =========================
# 🔔 СОЗДАНИЕ
# =========================

def create_notification(client_id, message, level="info"):
    notif = {
        "client_id": client_id,
        "message": message,
        "level": level,  # info / warning / danger
        "created_at": datetime.now(),
        "is_read": False
    }

    db.add_notification(notif)

    return notif


# =========================
# 💰 ПРОВЕРКА ОПЛАТЫ
# =========================

def check_payment_notifications():
    clients = db.get_all_clients()
    now = datetime.now()

    created = []

    for c in clients:
        client_id = c["id"]

        # =========================
        # 📅 СРОК АБОНЕМЕНТА
        # =========================

        end = c.get("subscription_end")
        if end:
            end = parse_dt(end)

            days_left = (end - now).days

            # 🔴 просрочен
            if now > end:
                if not already_notified(client_id, "expired"):
                    n = create_notification(
                        client_id,
                        f"{c['name']}: абонемент истёк",
                        "danger"
                    )
                    mark_notified(client_id, "expired")
                    created.append(n)

            # ⚠️ скоро закончится
            elif days_left <= DAYS_WARNING:
                if not already_notified(client_id, "expiring"):
                    n = create_notification(
                        client_id,
                        f"{c['name']}: осталось {days_left} дн.",
                        "warning"
                    )
                    mark_notified(client_id, "expiring")
                    created.append(n)

        # =========================
        # 🔢 ПОСЕЩЕНИЯ
        # =========================

        visits = c.get("visits_left")

        if visits is not None:

            # 🔴 закончились
            if visits <= 0:
                if not already_notified(client_id, "no_visits"):
                    n = create_notification(
                        client_id,
                        f"{c['name']}: закончились посещения",
                        "danger"
                    )
                    mark_notified(client_id, "no_visits")
                    created.append(n)

            # ⚠️ мало осталось
            elif visits <= VISITS_WARNING:
                if not already_notified(client_id, "low_visits"):
                    n = create_notification(
                        client_id,
                        f"{c['name']}: осталось {visits} посещений",
                        "warning"
                    )
                    mark_notified(client_id, "low_visits")
                    created.append(n)

    return created


# =========================
# 🚫 ПРОВЕРКА ДЛЯ ДОСТУПА
# =========================

def is_payment_valid(client):
    """
    Использовать в access_service
    """

    now = datetime.now()

    # срок
    end = client.get("subscription_end")
    if end:
        end = parse_dt(end)
        if now > end:
            return False, "Абонемент истёк"

    # посещения
    visits = client.get("visits_left")
    if visits is not None and visits <= 0:
        return False, "Нет посещений"

    return True, None


# =========================
# 📥 ПОЛУЧЕНИЕ
# =========================

def get_notifications(unread_only=False):
    notifs = db.get_notifications()

    if unread_only:
        notifs = [n for n in notifs if not n["is_read"]]

    return notifs


def mark_as_read(notification_id):
    db.update_notification(notification_id, {"is_read": True})


def clear_all():
    db.clear_notifications()


# =========================
# 🧠 АНТИ-СПАМ
# =========================

def already_notified(client_id, notif_type):
    return db.get_client_notification_flag(client_id, notif_type)


def mark_notified(client_id, notif_type):
    db.set_client_notification_flag(client_id, notif_type)


# =========================
# 🧩 УТИЛИТЫ
# =========================

def parse_dt(dt):
    if isinstance(dt, str):
        return datetime.fromisoformat(dt)
    return dt


def issue_subscription(client_id, days=None, visits=None):
    from datetime import datetime, timedelta
    import database as db

    client = db.get_client_by_id(client_id)

    if not client:
        return {"status": "error", "message": "Клиент не найден"}

    update = {}

    if days:
        update["subscription_end"] = datetime.now() + timedelta(days=days)

    if visits is not None:
        update["visits_left"] = visits

    update["subscription_start"] = datetime.now()

    db.update_client(client_id, update)

    return {"status": "success"}