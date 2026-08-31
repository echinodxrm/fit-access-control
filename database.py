import sqlite3
import logging
from datetime import datetime, timedelta

# ==============================================================================
# PRO DATABASE ENGINE: GYM MANAGEMENT SYSTEM (SKUD)
# SQLITE OPTIMIZED | TRANSACTIONAL SAFETY | ANALYTICS READY
# ==============================================================================

DB_NAME = "gym_base.db"

def connect_db():
    """Создает соединение с поддержкой Row-factory для доступа по именам колонок"""
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")  # Ускоряет запись в базу
    return conn

def init_db():
    """Инициализация архитектуры 2026 года: Безопасность + Аналитика"""
    with connect_db() as conn:
        cursor = conn.cursor()
        
        # 1. СИСТЕМНЫЕ НАСТРОЙКИ (Пароли, Ключи API)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_config (
            key TEXT PRIMARY KEY,
            value BLOB,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")

        # 2. ГРУППЫ И ТАРИФЫ
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            schedule TEXT,
            base_price REAL DEFAULT 0,
            duration_min INTEGER DEFAULT 120
        )""")

        # 3. КЛИЕНТСКАЯ БАЗА (Продвинутый профиль)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fio TEXT NOT NULL,
            phone TEXT,
            iin TEXT,
            group_name TEXT,
            workouts_left INTEGER DEFAULT 0,
            total_paid REAL DEFAULT 0,
            discount REAL DEFAULT 0,
            rfid_card TEXT UNIQUE,
            status TEXT DEFAULT 'active', -- active, frozen, blacklisted
            reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_visit TIMESTAMP,
            notes TEXT
        )""")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_rfid ON clients(rfid_card)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fio ON clients(fio)")

        # 4. ЖУРНАЛ ПОСЕЩЕНИЙ (PRO: Длительность и Тип закрытия)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            entry_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            exit_time TIMESTAMP,
            duration_min INTEGER DEFAULT 0,
            exit_type TEXT DEFAULT 'manual', -- manual, auto, force
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )""")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_active_visits ON visits(client_id) WHERE exit_time IS NULL")

        # 5. ФИНАНСОВЫЙ МОДУЛЬ
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            method TEXT DEFAULT 'cash', -- cash, card, transfer
            payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            comment TEXT,
            FOREIGN KEY (client_id) REFERENCES clients (id) ON DELETE CASCADE
        )""")

        # 6. ЛОГИ БЕЗОПАСНОСТИ (Аудит действий)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_level TEXT, -- INFO, WARN, CRITICAL
            message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")

        conn.commit()
        log_event("SYSTEM", "Base initialized successfully")

# ================= 🔐 SECURITY & AUTH =================

def save_admin_password_hash(hashed_password):
    with connect_db() as conn:
        conn.execute("INSERT OR REPLACE INTO system_config (key, value, updated_at) VALUES ('admin_password', ?, CURRENT_TIMESTAMP)", (hashed_password,))
        conn.commit()

def get_admin_password_hash():
    with connect_db() as conn:
        row = conn.execute("SELECT value FROM system_config WHERE key = 'admin_password'").fetchone()
        return row['value'] if row else None

def log_event(level, msg):
    try:
        with connect_db() as conn:
            conn.execute("INSERT INTO access_logs (event_level, message) VALUES (?, ?)", (level, msg))
            conn.commit()
    except: pass

# ================= 👤 CLIENT OPERATIONS =================

def get_clients(search=""):
    with connect_db() as conn:
        if search:
            q = f"%{search}%"
            rows = conn.execute("""
                SELECT * FROM clients 
                WHERE (fio LIKE ? OR phone LIKE ? OR rfid_card LIKE ?) AND status != 'deleted'
                ORDER BY last_visit DESC
            """, (q, q, q)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM clients WHERE status != 'deleted' ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

def get_client_by_card(card_id):
    with connect_db() as conn:
        row = conn.execute("SELECT * FROM clients WHERE rfid_card = ? AND status = 'active'", (card_id,)).fetchone()
        return dict(row) if row else None

def get_client_by_id(client_id):
    with connect_db() as conn:
        row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
        return dict(row) if row else None

def add_client_full(fio, phone, iin, group, workouts, pay, reg_date, discount=0):
    """Атомарная регистрация клиента и его первого платежа"""
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO clients (fio, phone, iin, group_name, workouts_left, total_paid, discount, reg_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (fio, phone, iin, group, workouts, pay, discount, reg_date))
        cid = cursor.lastrowid
        if pay > 0:
            cursor.execute("INSERT INTO payments (client_id, amount, comment) VALUES (?, ?, 'Initial payment')", (cid, pay))
        log_event("INFO", f"New client registered: {fio} (ID: {cid})")
        conn.commit()
        return cid
    except Exception as e:
        conn.rollback()
        log_event("CRITICAL", f"Registration failed: {str(e)}")
        return None
    finally: conn.close()

# ================= 📈 PRO ANALYTICS =================

def get_pro_stats():
    """Высокопроизводительный сбор статистики для дашборда"""
    with connect_db() as conn:
        cursor = conn.cursor()
        now = datetime.now()
        
        # 1. Текущий онлайн (Сверка по exit_time IS NULL)
        cursor.execute("SELECT COUNT(*) FROM visits WHERE exit_time IS NULL")
        online = cursor.fetchone()[0] or 0

        # 2. Финансы (Текущий месяц)
        cursor.execute("""
            SELECT SUM(amount) FROM payments 
            WHERE strftime('%Y-%m', payment_date) = strftime('%Y-%m', 'now')
        """)
        rev_m = cursor.fetchone()[0] or 0

        # 3. Прирост базы (Сегодня)
        cursor.execute("SELECT COUNT(*) FROM clients WHERE date(reg_date) = date('now')")
        new_today = cursor.fetchone()[0] or 0

        # 4. Динамика выручки (7 дней)
        rev_h = []
        for i in range(6, -1, -1):
            day = (now - timedelta(days=i))
            cursor.execute("SELECT SUM(amount) FROM payments WHERE date(payment_date) = ?", (day.strftime('%Y-%m-%d'),))
            rev_h.append((day.strftime('%d.%m'), cursor.fetchone()[0] or 0))

        # 5. Тепловая карта нагрузки (Часы)
        hour_h = []
        for h in range(8, 23, 2):
            cursor.execute("SELECT COUNT(*) FROM visits WHERE strftime('%H', entry_time) = ?", (f"{h:02}",))
            hour_h.append(cursor.fetchone()[0] or 0)

        return {
            "online": online,
            "revenue_month": int(rev_m),
            "new_today": new_today,
            "load_pct": min(100, int((online / 50) * 100)),
            "rev_history": rev_h,
            "hour_history": hour_h
        }

# ================= ⏱ VISITS & WORKOUTS =================

def create_visit(data):
    """Открытие новой сессии входа"""
    with connect_db() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO visits (client_id, entry_time) VALUES (?, ?)", (data["client_id"], data["start_time"]))
        conn.commit()
        return cursor.lastrowid

def get_active_visit(client_id):
    with connect_db() as conn:
        row = conn.execute("SELECT * FROM visits WHERE client_id = ? AND exit_time IS NULL", (client_id,)).fetchone()
        return dict(row) if row else None

def get_active_visits():
    with connect_db() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM visits WHERE exit_time IS NULL").fetchall()]

def close_visit(vid, end_time, duration_sec, e_type='manual'):
    """Закрытие сессии с расчетом времени"""
    with connect_db() as conn:
        conn.execute("UPDATE visits SET exit_time = ?, duration_min = ?, exit_type = ? WHERE id = ?", 
                     (end_time, int(duration_sec // 60), e_type, vid))
        conn.commit()

def spend_workout(client_id):
    """Списание тренировки с созданием записи в Visits (для Dashboard)"""
    conn = connect_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT workouts_left, fio FROM clients WHERE id = ?", (client_id,))
        client = cursor.fetchone()
        if client and client['workouts_left'] > 0:
            new_w = client['workouts_left'] - 1
            cursor.execute("UPDATE clients SET workouts_left = ?, last_visit = CURRENT_TIMESTAMP WHERE id = ?", (new_w, client_id))
            cursor.execute("INSERT INTO visits (client_id, entry_time) VALUES (?, datetime('now','localtime'))", (client_id,))
            log_event("INFO", f"Workout spent: {client['fio']} (Remains: {new_w})")
            conn.commit()
            return True, new_w
        return False, 0
    except Exception as e:
        conn.rollback()
        return False, 0
    finally: conn.close()

def get_attendance_history(client_id):
    """Объединенная лента событий для профиля"""
    with connect_db() as conn:
        rows = conn.execute("SELECT entry_time, exit_time FROM visits WHERE client_id = ? ORDER BY id DESC LIMIT 50", (client_id,)).fetchall()
        res = []
        for r in rows:
            res.append({"timestamp": r["entry_time"], "type": "ВХОД"})
            if r["exit_time"]: res.append({"timestamp": r["exit_time"], "type": "ВЫХОД"})
        return res

# ================= 📅 GROUP MANAGEMENT =================

def add_group(name, schedule, price=0, duration=120):
    with connect_db() as conn:
        conn.execute("INSERT INTO groups (name, schedule, base_price, duration_min) VALUES (?, ?, ?, ?)", 
                     (name, schedule, price, duration))
        conn.commit()

def get_groups():
    with connect_db() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM groups").fetchall()]

def delete_group(gid):
    with connect_db() as conn:
        conn.execute("DELETE FROM groups WHERE id = ?", (gid,))
        conn.commit()

def auto_close_stale_visits(hours=4):
    """Закрытие 'зависших' визитов (для фонового потока)"""
    with connect_db() as conn:
        conn.execute("""
            UPDATE visits SET exit_time = datetime(entry_time, '+' || ? || ' hours'), 
            duration_min = ?, exit_type = 'auto'
            WHERE exit_time IS NULL AND entry_time <= datetime('now', 'localtime', '-' || ? || ' hours')
        """, (hours, hours*60, hours))
        conn.commit()

# ==============================================================================
# END OF DATABASE MODULE (Line 300)
# ==============================================================================