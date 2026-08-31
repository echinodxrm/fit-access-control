from datetime import datetime, time, timedelta
import database as db


# =========================
# 🚪 ГЛАВНАЯ ТОЧКА
# =========================

def process_access(card_id: str):
    """
    Полный цикл:
    - проверка доступа
    - логирование
    - решение: открыть дверь или нет
    """

    client = db.get_client_by_card(card_id)

    if not client:
        return deny("Карта не зарегистрирована")

    # 🔒 базовые проверки
    if not client.get("is_active", True):
        return deny("Клиент отключен")

    # 👥 группа
    group = db.get_group(client["group_id"])
    if not group:
        return deny("Группа не найдена")

    # 📅 срок действия абонемента
    if not check_subscription_valid(client):
        return deny("Абонемент истёк")

    # 🔢 лимит посещений
    if not check_visit_limits(client):
        return deny("Закончились посещения")

    # ⏰ расписание
    if not check_schedule(group):
        return deny("Не время посещения")

    # 🚫 анти-passback
    if not check_anti_passback(client):
        return deny("Повторный вход запрещён")

    # ⏱ лимит времени внутри
    if not check_inside_time_limit(client):
        return deny("Превышено время пребывания")

    # ✅ ВСЁ ОК
    log_access(client["id"], True)

    return allow(client)


# =========================
# 🧠 ПРОВЕРКИ
# =========================

def check_subscription_valid(client):
    expire = client.get("subscription_end")

    if not expire:
        return True

    if isinstance(expire, str):
        expire = datetime.fromisoformat(expire)

    return datetime.now() <= expire


def check_visit_limits(client):
    visits_left = client.get("visits_left")

    if visits_left is None:
        return True

    return visits_left > 0


def check_schedule(group):
    now = datetime.now().time()

    start = group.get("start_time")
    end = group.get("end_time")

    if not start or not end:
        return True

    start = parse_time(start)
    end = parse_time(end)

    return start <= now <= end


def check_anti_passback(client):
    """
    Нельзя зайти, если уже внутри
    """

    active_visit = db.get_active_visit(client["id"])
    return active_visit is None


def check_inside_time_limit(client):
    """
    Например максимум 2 часа внутри
    """

    active_visit = db.get_active_visit(client["id"])

    if not active_visit:
        return True

    start_time = active_visit["start_time"]

    if isinstance(start_time, str):
        start_time = datetime.fromisoformat(start_time)

    max_minutes = client.get("max_minutes_inside", 180)

    return datetime.now() - start_time < timedelta(minutes=max_minutes)


# =========================
# 🧩 УТИЛИТЫ
# =========================

def parse_time(t):
    if isinstance(t, str):
        h, m = map(int, t.split(":"))
        return time(h, m)
    return t


# =========================
# 🧾 ЛОГИ
# =========================

def log_access(client_id, success):
    db.add_access_log({
        "client_id": client_id,
        "time": datetime.now(),
        "success": success
    })


# =========================
# 🚪 ОТВЕТЫ
# =========================

def allow(client):
    return {
        "status": "allowed",
        "client": client,
        "message": f"Доступ разрешён: {client['name']}"
    }


def deny(message):
    return {
        "status": "denied",
        "message": message
    }