from datetime import datetime, timedelta
import database as db


# =========================
# 👤 СОЗДАНИЕ КЛИЕНТА
# =========================

def create_client(name, phone=None, group_id=None, card_id=None):
    # 🚫 проверка карты
    if card_id and db.get_client_by_card(card_id):
        return error("Карта уже используется")

    # 🚫 проверка телефона (опционально)
    if phone and db.get_client_by_phone(phone):
        return error("Телефон уже зарегистрирован")

    client = {
        "name": name,
        "phone": phone,
        "group_id": group_id,
        "card_id": card_id,
        "created_at": datetime.now(),
        "is_active": True,
        "visits_left": None,
        "subscription_end": None
    }

    db.add_client(client)

    return success("Клиент создан")


# =========================
# 🔍 ПОЛУЧЕНИЕ / ПОИСК
# =========================

def get_client_by_id(client_id):
    return db.get_client_by_id(client_id)


def search_clients(query):
    """
    Поиск по имени / телефону / карте
    """
    return db.search_clients(query)


def get_all_clients():
    return db.get_all_clients()


# =========================
# ✏️ ОБНОВЛЕНИЕ
# =========================

def update_client(client_id, **kwargs):
    client = db.get_client_by_id(client_id)

    if not client:
        return error("Клиент не найден")

    # 🚫 проверка карты
    if "card_id" in kwargs:
        existing = db.get_client_by_card(kwargs["card_id"])
        if existing and existing["id"] != client_id:
            return error("Карта уже привязана к другому клиенту")

    db.update_client(client_id, kwargs)

    return success("Клиент обновлён")


# =========================
# ❌ УДАЛЕНИЕ
# =========================

def delete_client(client_id):
    db.delete_client(client_id)
    return success("Клиент удалён")


# =========================
# 💳 АБОНЕМЕНТ
# =========================

def issue_subscription(client_id, days=None, visits=None):
    """
    Выдать абонемент:
    days — срок
    visits — количество посещений
    """

    client = db.get_client_by_id(client_id)

    if not client:
        return error("Клиент не найден")

    update = {}

    if days:
        update["subscription_end"] = datetime.now() + timedelta(days=days)

    if visits is not None:
        update["visits_left"] = visits

    db.update_client(client_id, update)

    return success("Абонемент выдан")


def extend_subscription(client_id, days):
    client = db.get_client_by_id(client_id)

    if not client:
        return error("Клиент не найден")

    current = client.get("subscription_end")

    if current:
        if isinstance(current, str):
            current = datetime.fromisoformat(current)
        new_date = current + timedelta(days=days)
    else:
        new_date = datetime.now() + timedelta(days=days)

    db.update_client(client_id, {"subscription_end": new_date})

    return success("Абонемент продлён")


def add_visits(client_id, visits):
    client = db.get_client_by_id(client_id)

    if not client:
        return error("Клиент не найден")

    current = client.get("visits_left") or 0

    db.update_client(client_id, {
        "visits_left": current + visits
    })

    return success("Посещения добавлены")


# =========================
# 📊 СТАТИСТИКА
# =========================

def get_client_stats(client_id):
    visits = db.get_visits_by_client(client_id)

    total = len(visits)

    last_visit = visits[-1]["start_time"] if visits else None

    inside = db.get_active_visit(client_id) is not None

    return {
        "total_visits": total,
        "last_visit": last_visit,
        "inside_now": inside
    }


# =========================
# 🚫 АКТИВАЦИЯ / ДЕАКТИВАЦИЯ
# =========================

def deactivate_client(client_id):
    db.update_client(client_id, {"is_active": False})
    return success("Клиент отключён")


def activate_client(client_id):
    db.update_client(client_id, {"is_active": True})
    return success("Клиент активирован")


# =========================
# 🧼 УТИЛИТЫ
# =========================

def success(message):
    return {"status": "success", "message": message}


def error(message):
    return {"status": "error", "message": message}