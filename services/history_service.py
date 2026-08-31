from datetime import datetime, timedelta
import database as db


# =========================
# 🚪 ОСНОВНАЯ ЛОГИКА
# =========================

def process_visit_by_card(card_id: str):
    client = db.get_client_by_card(card_id)

    if not client:
        return error("Карта не найдена")

    if not client.get("is_active", True):
        return error("Клиент отключен")

    now = datetime.now()

    # ❌ уже внутри
    active_visit = db.get_active_visit(client["id"])
    if active_visit:
        return error("Клиент уже внутри")

    # 🧠 группа
    group = db.get_group(client["group_id"])
    if not group:
        return error("Группа не найдена")

    duration_min = group.get("duration_minutes", 60)

    planned_end = now + timedelta(minutes=duration_min)

    visit = {
        "client_id": client["id"],
        "start_time": now,
        "planned_end_time": planned_end,
        "end_time": None
    }

    visit_id = db.create_visit(visit)

    # лог входа
    db.add_access_log({
        "client_id": client["id"],
        "time": now,
        "success": True,
        "event": "enter"
    })

    return {
        "status": "enter",
        "client": client,
        "visit_id": visit_id,
        "start_time": now,
        "planned_end": planned_end
    }


# =========================
# ⏱ АВТО ЗАВЕРШЕНИЕ
# =========================

def auto_close_expired_visits():
    visits = db.get_active_visits()
    now = datetime.now()

    closed = []

    for v in visits:
        end = v.get("planned_end_time")

        if not end:
            continue

        end = parse_dt(end)

        if now >= end:
            start = parse_dt(v["start_time"])
            duration = (end - start).total_seconds()

            db.close_visit(
                visit_id=v["id"],
                end_time=end,
                duration=duration
            )

            # лог выхода
            db.add_access_log({
                "client_id": v["client_id"],
                "time": end,
                "success": True,
                "event": "auto_exit"
            })

            closed.append({
                "client_id": v["client_id"],
                "visit_id": v["id"]
            })

    return closed


# =========================
# 🔴 РУЧНОЙ ВЫХОД (если нужен)
# =========================

def manual_exit(client_id):
    active_visit = db.get_active_visit(client_id)

    if not active_visit:
        return error("Клиент не внутри")

    now = datetime.now()

    start = parse_dt(active_visit["start_time"])
    duration = (now - start).total_seconds()

    db.close_visit(
        visit_id=active_visit["id"],
        end_time=now,
        duration=duration
    )

    db.add_access_log({
        "client_id": client_id,
        "time": now,
        "success": True,
        "event": "manual_exit"
    })

    return success("Выход выполнен")


# =========================
# 👀 КТО СЕЙЧАС ВНУТРИ
# =========================

def get_clients_inside():
    visits = db.get_active_visits()
    now = datetime.now()

    result = []

    for v in visits:
        client = db.get_client_by_id(v["client_id"])

        end = parse_dt(v.get("planned_end_time"))
        start = parse_dt(v.get("start_time"))

        remaining = (end - now).total_seconds() if end else None
        duration = (now - start).total_seconds()

        result.append({
            "client": client,
            "start_time": start,
            "planned_end": end,
            "remaining_sec": max(0, int(remaining)) if remaining else None,
            "duration_sec": int(duration)
        })

    return result


# =========================
# 🧩 УТИЛИТЫ
# =========================

def parse_dt(dt):
    if isinstance(dt, str):
        return datetime.fromisoformat(dt)
    return dt


def success(message):
    return {"status": "success", "message": message}


def error(message):
    return {"status": "error", "message": message}