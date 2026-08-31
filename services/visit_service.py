from datetime import datetime, timedelta
import database as db

# =========================
# 🚪 ОСНОВНАЯ ЛОГИКА
# =========================

def process_visit_by_card(card_id: str):
    """
    Интеллектуальная обработка входа/выхода. 
    Автоматически определяет действие и логирует результат.
    """
    try:
        # 1. Поиск клиента
        client = db.get_client_by_card(card_id)
        if not client:
            db.log_event("DANGER", f"Попытка доступа неизвестной картой: {card_id}")
            return error("Карта не зарегистрирована")

        client_id = client["id"]
        client_fio = client["fio"]
        now = datetime.now()

        # 2. Проверка активного визита (Check-out)
        active_visit = db.get_active_visit(client_id)

        if active_visit:
            return _handle_exit(client, active_visit, now)
        
        # 3. Проверка возможности входа (Check-in)
        return _handle_entry(client, now)

    except Exception as e:
        db.log_event("ERROR", f"Критический сбой в visit_service: {str(e)}")
        return error("Системная ошибка доступа")

def _handle_entry(client, now):
    """Логика регистрации входа"""
    client_id = client["id"]
    
    # Проверка заморозки или статуса (если добавите в будущем)
    if client.get("status") == "frozen":
        return error("Абонемент заморожен")

    if client.get("workouts_left", 0) <= 0:
        db.log_event("WARNING", f"Отказ: {client['fio']} (закончились тренировки)")
        return error("Нет доступных тренировок!")

    # Списание тренировки (атомарная операция в БД)
    success_spend, new_count = db.spend_workout(client_id)
    if not success_spend:
        return error("Ошибка списания баланса")

    # Планируем время (PRO: берем из настроек группы, если есть)
    duration_min = client.get("group_duration") or 120 
    planned_end = now + timedelta(minutes=duration_min)

    visit_data = {
        "client_id": client_id,
        "start_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "planned_end_time": planned_end.strftime("%Y-%m-%d %H:%M:%S")
    }

    db.create_visit(visit_data)
    db.log_event("INFO", f"Вход: {client['fio']}. Остаток: {new_count}")

    return {
        "status": "enter",
        "message": f"Добро пожаловать, {client['fio']}!",
        "client": client,
        "workouts_left": new_count
    }

def _handle_exit(client, active_visit, now):
    """Логика регистрации выхода"""
    raw_start = active_visit.get("entry_time") or active_visit.get("start_time")
    start_time = parse_dt(raw_start)
    
    duration_seconds = (now - start_time).total_seconds() if start_time else 0
    duration_min = int(duration_seconds // 60)

    db.close_visit(
        visit_id=active_visit["id"],
        end_time=now.strftime("%Y-%m-%d %H:%M:%S"),
        duration=duration_seconds
    )
    
    db.log_event("INFO", f"Выход: {client['fio']}. Пробыл: {duration_min} мин.")

    return {
        "status": "exit",
        "message": f"До свидания, {client['fio']}!",
        "client": client,
        "duration_min": duration_min
    }

# =========================
# ⏱ СЛУЖЕБНЫЕ ФУНКЦИИ
# =========================

def auto_close_expired_visits():
    """Профессиональное закрытие просроченных сессий"""
    try:
        active_visits = db.get_active_visits()
        now = datetime.now()
        closed_count = 0

        for v in active_visits:
            planned_end = parse_dt(v.get("planned_end_time"))
            
            if planned_end and now >= planned_end:
                start = parse_dt(v.get("entry_time") or v.get("start_time"))
                duration = (planned_end - start).total_seconds() if start else 0

                db.close_visit(
                    visit_id=v["id"],
                    end_time=planned_end.strftime("%Y-%m-%d %H:%M:%S"),
                    duration=duration
                )
                
                # Помечаем в логах, что закрыто системой
                client = db.get_client_by_id(v["client_id"])
                name = client["fio"] if client else "ID " + str(v["client_id"])
                db.log_event("SYSTEM", f"Авто-выход: {name} (таймаут)")
                
                closed_count += 1
                
        return closed_count
    except Exception as e:
        print(f"Ошибка автозакрытия: {e}")
        return 0

def parse_dt(dt):
    """Универсальный парсер дат для разных форматов SQLite"""
    if not dt: return None
    if isinstance(dt, datetime): return dt
    
    formats = [
        "%Y-%m-%d %H:%M:%S", 
        "%Y-%m-%dT%H:%M:%S.%f", 
        "%Y-%m-%dT%H:%M:%S",
        "%d.%m.%Y %H:%M:%S"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(dt, fmt)
        except:
            continue
    return None

def error(message):
    return {"status": "error", "message": message}