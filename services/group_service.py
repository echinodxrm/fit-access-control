import database as db
from datetime import datetime


# =========================
# 👥 СОЗДАНИЕ ГРУППЫ
# =========================

def create_group(name, duration_minutes=None, is_child=False,
                 start_time=None, end_time=None, days=None):
    """
    days = ["mon", "wed", "fri"]
    """

    if db.get_group_by_name(name):
        return error("Группа уже существует")

    group = {
        "name": name,
        "duration_minutes": duration_minutes,
        "is_child": is_child,
        "start_time": start_time,
        "end_time": end_time,
        "days": days or [],
        "created_at": datetime.now()
    }

    db.add_group(group)

    return success("Группа создана")


# =========================
# 📋 ПОЛУЧЕНИЕ
# =========================

def get_group(group_id):
    return db.get_group(group_id)


def get_all_groups():
    return db.get_groups()


# =========================
# ✏️ ОБНОВЛЕНИЕ
# =========================

def update_group(group_id, **kwargs):
    group = db.get_group(group_id)

    if not group:
        return error("Группа не найдена")

    if "name" in kwargs:
        existing = db.get_group_by_name(kwargs["name"])
        if existing and existing["id"] != group_id:
            return error("Группа с таким именем уже есть")

    db.update_group(group_id, kwargs)

    return success("Группа обновлена")


# =========================
# ❌ УДАЛЕНИЕ
# =========================

def delete_group(group_id):
    clients = db.get_clients_by_group(group_id)

    if clients:
        return error("Нельзя удалить группу: есть клиенты")

    db.delete_group(group_id)

    return success("Группа удалена")


# =========================
# 👤 КЛИЕНТЫ В ГРУППЕ
# =========================

def get_clients_in_group(group_id):
    return db.get_clients_by_group(group_id)


def assign_client_to_group(client_id, group_id):
    client = db.get_client_by_id(client_id)

    if not client:
        return error("Клиент не найден")

    group = db.get_group(group_id)

    if not group:
        return error("Группа не найдена")

    db.update_client(client_id, {"group_id": group_id})

    return success("Клиент добавлен в группу")


def remove_client_from_group(client_id):
    db.update_client(client_id, {"group_id": None})
    return success("Клиент убран из группы")


# =========================
# ⏰ ПРОВЕРКА РАСПИСАНИЯ
# =========================

def is_group_active_now(group):
    """
    Используется в access_service
    """

    if not group:
        return False

    now = datetime.now()
    current_time = now.time()
    weekday = now.strftime("%a").lower()[:3]  # mon, tue...

    # проверка дня
    if group.get("days"):
        if weekday not in group["days"]:
            return False

    # проверка времени
    start = group.get("start_time")
    end = group.get("end_time")

    if start and end:
        start = parse_time(start)
        end = parse_time(end)

        if not (start <= current_time <= end):
            return False

    return True


# =========================
# 📊 СТАТИСТИКА
# =========================

def get_group_stats(group_id):
    clients = db.get_clients_by_group(group_id)

    total_clients = len(clients)

    active_now = 0

    for c in clients:
        if db.get_active_visit(c["id"]):
            active_now += 1

    return {
        "total_clients": total_clients,
        "inside_now": active_now
    }


# =========================
# 🧩 УТИЛИТЫ
# =========================

def parse_time(t):
    from datetime import time

    if isinstance(t, str):
        h, m = map(int, t.split(":"))
        return time(h, m)
    return t


def success(message):
    return {"status": "success", "message": message}


def error(message):
    return {"status": "error", "message": message}