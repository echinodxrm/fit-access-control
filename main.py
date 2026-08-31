import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
import time
import threading
import os

# Твои модули
import database as db
import ui_components as ui
import config as cfg
from services.dashboard import DashboardFrame

# Hardware (RFID и прочее)
try:
    from skud_hardware import SkudController
except ImportError:
    class SkudController:
        def start(self, **kwargs): pass
        def stop(self): pass
        def open_lock(self): pass

# Сервисы
try:
    from services.visit_service import process_visit_by_card, auto_close_expired_visits
    from services.notification_service import check_payment_notifications
except ImportError:
    def process_visit_by_card(uid): return {"status": "error"}
    def auto_close_expired_visits(): pass
    def check_payment_notifications(): pass

# --- КОНСТАНТЫ И ЦВЕТА ---
ctk.set_appearance_mode("dark")
COLORS = ui.COLORS 

class GymApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        db.init_db()

        # import security.hash as pwd_manager
        # new_hash = pwd_manager.hash_password("")
        # db.save_admin_password_hash(new_hash)
        # 1. Скрываем основное окно до успешной авторизации
        self.withdraw()

        # 2. Инициализация БД (создание таблиц если их нет)


        # 3. ПОКАЗЫВАЕМ ОКНО ВХОДА
        self.show_login()

    def show_login(self):
        self.login_win = ui.LoginWindow(on_success=self.unlock_app)

    def unlock_app(self):
        """Запуск основного интерфейса после логина"""
        if hasattr(self, 'login_win'):
            self.login_win.destroy() # ЗАКРЫВАЕМ ОКНО ВХОДА

        self.deiconify() # Показываем основное окно

        # Настройка окна
        self.title(cfg.APP_TITLE if hasattr(cfg, 'APP_TITLE') else "GYM SKUD SYSTEM")
        self.geometry("1300x850")
        self.configure(fg_color=COLORS["bg"])

        # Сетка интерфейса
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Переменные состояния
        self.active_tab = None
        self.nav_buttons = {}

        # Создание элементов (сайдбар и страницы)
        self.create_sidebar()
        self.create_pages()
        
        # Инициализация железа и фоновых задач
        self.skud = SkudController()
        self.init_rfid()

        self.stop_event = threading.Event()
        self.bg_thread = threading.Thread(target=self.background_loop, daemon=True)
        self.bg_thread.start()

        # Запуск цикла обновления статистики
        self.refresh_dashboard()

        # Запуск с главной страницы
        self.show_list_tab()

    def init_rfid(self):
        try:
            self.skud.start(
                callback_success=self.on_rfid_scan,
                callback_fail=self.on_rfid_fail
            )
        except Exception as e:
            print(f"RFID Error: {e}")

    def background_loop(self):
        while not self.stop_event.is_set():
            try:
                auto_close_expired_visits()
                check_payment_notifications()
            except Exception as e:
                print(f"Background Error: {e}")
            time.sleep(15)

    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=260, fg_color=COLORS["sidebar"], corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.logo_label = ctk.CTkLabel(
            self.sidebar, text="CONTROL SYSTEM", font=("Segoe UI", 24, "bold"), text_color=COLORS["accent"]
        )
        self.logo_label.pack(pady=(40, 40))

        self.nav_btn("list", "👥 Список клиентов", self.show_list_tab)
        self.nav_btn("add", "➕ Новый клиент", self.show_add_tab)
        self.nav_btn("groups", "📅 Управление группами", self.show_groups_tab)
        self.nav_btn("stats", "📊 Статистика", self.show_stats_tab)
        self.nav_btn("settings", "⚙️ Настройки", self.show_settings_tab)

        self.info_box = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.info_box.pack(side="bottom", fill="x", pady=20)
        
        self.status_lbl = ctk.CTkLabel(self.info_box, text="Система готова", text_color=COLORS["subtext"], font=("Segoe UI", 11))
        self.status_lbl.pack()

    def nav_btn(self, key, text, cmd):
        btn = ctk.CTkButton(
            self.sidebar, text=text, anchor="w", height=50, corner_radius=10,
            fg_color="transparent", text_color=COLORS["subtext"],
            font=("Segoe UI", 14, "bold"), command=cmd, hover_color=COLORS["card"]
        )
        btn.pack(fill="x", padx=15, pady=4)
        self.nav_buttons[key] = btn

    def set_active_style(self, key):
        for k, btn in self.nav_buttons.items():
            if k == key: 
                btn.configure(fg_color=COLORS["accent"], text_color="#12141E")
            else: 
                btn.configure(fg_color="transparent", text_color=COLORS["subtext"])

    def create_pages(self):
        self.page_list = ctk.CTkFrame(self, fg_color="transparent")
        self.page_add = ctk.CTkFrame(self, fg_color="transparent")
        self.page_groups = ctk.CTkFrame(self, fg_color="transparent")
        self.page_stats = ctk.CTkFrame(self, fg_color="transparent")
        self.page_settings = ctk.CTkFrame(self, fg_color="transparent")

        self.setup_list_ui()
        self.setup_add_ui()
        self.setup_groups_ui()
        self.setup_stats_ui()
        self.setup_settings_ui()

    def setup_list_ui(self):
        self.page_list.grid_columnconfigure(0, weight=1)
        self.page_list.grid_rowconfigure(2, weight=1)
        header = ctk.CTkLabel(self.page_list, text="База клиентов", font=("Segoe UI", 28, "bold"), text_color=COLORS["text"])
        header.grid(row=0, column=0, padx=35, pady=(35, 15), sticky="w")
        
        self.search_entry = ctk.CTkEntry(
            self.page_list, placeholder_text="Поиск по ФИО, ИИН или Телефону...",
            height=50, corner_radius=12, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"]
        )
        self.search_entry.grid(row=1, column=0, padx=35, pady=10, sticky="ew")
        self.search_entry.bind("<KeyRelease>", lambda e: self.refresh_list())
        
        self.list_scroll = ctk.CTkScrollableFrame(self.page_list, fg_color="transparent")
        self.list_scroll.grid(row=2, column=0, padx=35, pady=10, sticky="nsew")

    def setup_add_ui(self):
        self.page_add.grid_columnconfigure(0, weight=1)
        container = ctk.CTkFrame(self.page_add, fg_color=COLORS["card"], corner_radius=20)
        container.grid(row=0, column=0, padx=100, pady=50, sticky="nsew")
        
        ctk.CTkLabel(container, text="Регистрация нового клиента", font=("Segoe UI", 22, "bold"), text_color=COLORS["text"]).pack(pady=30)
        
        self.in_fio = self._create_field(container, "Фамилия Имя Отчество")
        self.in_phone = self._create_field(container, "Номер телефона")
        self.in_iin = self._create_field(container, "ИИН")
        self.in_workouts = self._create_field(container, "Количество тренировок (число)")
        
        groups = [g["name"] for g in db.get_groups()]
        if not groups: groups = ["Общая"]
        
        self.in_group = ctk.CTkOptionMenu(container, values=groups, height=45, corner_radius=8, fg_color=COLORS["sidebar"], button_color=COLORS["accent"], button_hover_color=COLORS["accent_hover"], text_color="#12141E")
        self.in_group.pack(pady=8, padx=100, fill="x")
        
        pay_frame = ctk.CTkFrame(container, fg_color="transparent")
        pay_frame.pack(pady=8, padx=100, fill="x")
        
        self.in_pay = ctk.CTkEntry(pay_frame, placeholder_text="Базовая цена (₸)", height=45, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"])
        self.in_pay.pack(side="left", expand=True, fill="x", padx=(0, 10))
        
        self.in_discount = ctk.CTkEntry(pay_frame, placeholder_text="Скидка (%)", width=120, height=45, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"])
        self.in_discount.pack(side="left")
        
        self.total_label = ctk.CTkLabel(container, text="Итого к оплате: 0 ₸", font=("Segoe UI", 18, "bold"), text_color=COLORS["success"])
        self.total_label.pack(pady=10)
        
        self.in_pay.bind("<KeyRelease>", self.calculate_total)
        self.in_discount.bind("<KeyRelease>", self.calculate_total)
        
        self.btn_save = ctk.CTkButton(container, text="ЗАРЕГИСТРИРОВАТЬ", height=55, corner_radius=12, fg_color=COLORS["accent"], text_color="#12141E", font=("Segoe UI", 16, "bold"), command=self.handle_save_client)
        self.btn_save.pack(pady=40, padx=100, fill="x")

    def _create_field(self, master, placeholder):
        e = ctk.CTkEntry(master, placeholder_text=placeholder, height=45, corner_radius=8, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"])
        e.pack(pady=8, padx=100, fill="x")
        return e

    def calculate_total(self, event=None):
        try:
            price = float(self.in_pay.get() or 0)
            disc = float(self.in_discount.get() or 0)
            final_price = price - (price * (disc / 100))
            self.total_label.configure(text=f"Итого к оплате: {final_price:.0f} ₸", text_color=COLORS["success"])
        except ValueError:
            self.total_label.configure(text="Итого к оплате: Ошибка", text_color=COLORS["danger"])

    def handle_save_client(self):
        try:
            fio = self.in_fio.get()
            if not fio: raise ValueError("ФИО обязательно")
            price = float(self.in_pay.get() or 0)
            disc = float(self.in_discount.get() or 0)
            final_price = price - (price * (disc / 100))
            db.add_client_full(fio=fio, phone=self.in_phone.get(), iin=self.in_iin.get(), group_name=self.in_group.get(), workouts=int(self.in_workouts.get() or 0), pay=final_price, reg_date=datetime.now().strftime("%d.%m.%Y"), discount=disc)
            ui.show_toast(self, f"Клиент {fio} добавлен!")
            self.show_list_tab()
            self._clear_add_form()
        except Exception as e:
            ui.show_toast(self, str(e), "error")

    def _clear_add_form(self):
        for entry in [self.in_fio, self.in_phone, self.in_iin, self.in_workouts, self.in_pay, self.in_discount]:
            entry.delete(0, 'end')
        self.total_label.configure(text="Итого к оплате: 0 ₸")

    def setup_groups_ui(self):
        self.page_groups.grid_columnconfigure(0, weight=1)
        self.page_groups.grid_rowconfigure(1, weight=1)
        top_bar = ctk.CTkFrame(self.page_groups, fg_color=COLORS["card"], height=100, corner_radius=15)
        top_bar.grid(row=0, column=0, padx=35, pady=25, sticky="ew")
        
        ctk.CTkLabel(top_bar, text="Создать группу:", font=("Segoe UI", 14, "bold"), text_color=COLORS["text"]).pack(side="left", padx=20)
        self.g_name_input = ctk.CTkEntry(top_bar, placeholder_text="Название группы", width=220, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"])
        self.g_name_input.pack(side="left", padx=10, pady=20)
        self.g_time_input = ctk.CTkEntry(top_bar, placeholder_text="Расписание (ПН 18:00)", width=220, fg_color=COLORS["sidebar"], border_color=COLORS["border"], text_color=COLORS["text"])
        self.g_time_input.pack(side="left", padx=10)
        
        ctk.CTkButton(top_bar, text="Добавить", width=120, fg_color=COLORS["accent"], text_color="#12141E", font=("Segoe UI", 14, "bold"), command=self.handle_add_group).pack(side="left", padx=20)
        
        self.group_scroll = ctk.CTkScrollableFrame(self.page_groups, fg_color="transparent")
        self.group_scroll.grid(row=1, column=0, padx=35, pady=0, sticky="nsew")

    def setup_stats_ui(self):
        self.dashboard = DashboardFrame(self.page_stats)
        self.dashboard.pack(fill="both", expand=True)

    def setup_settings_ui(self): 
        ctk.CTkLabel(self.page_settings, text="Настройки системы", font=("Segoe UI", 20), text_color=COLORS["text"]).pack(expand=True)

    def refresh_list(self):
        for child in self.list_scroll.winfo_children(): child.destroy()
        clients = db.get_clients(self.search_entry.get())
        for c in clients:
            ui.ClientCard(self.list_scroll, c, on_info=self.show_client_info, on_spend=self.handle_manual_spend).pack(fill="x", pady=5)

    def refresh_dashboard(self):
        """Тут магия: берем данные из БД и кидаем в Дашборд"""
        try:
            if hasattr(db, 'get_pro_stats'):
                data = db.get_pro_stats() # Вызываем из модуля database
                
                self.dashboard.update_data(
                    online=data.get('online', 0),
                    revenue_month=data.get('revenue_month', 0),
                    new_today=data.get('new_today', 0),
                    load_pct=data.get('load_pct', 0),
                    rev_history=data.get('rev_history', []),
                    hour_history=data.get('hour_history', [])
                )
        except Exception as e:
            print(f"Stats Update Error: {e}")

        self.after(30000, self.refresh_dashboard)

    def on_rfid_scan(self, uid):
        process_visit_by_card(uid)
        self.status_lbl.configure(text=f"Карта: {uid} - OK", text_color=COLORS["accent"])
        self.refresh_list()
        self.refresh_dashboard()

    def on_rfid_fail(self):
        self.status_lbl.configure(text="Ошибка чтения карты", text_color=COLORS["danger"])

    def show_list_tab(self): self._switch("list", self.page_list); self.refresh_list()
    def show_add_tab(self): self._switch("add", self.page_add)
    def show_groups_tab(self): self._switch("groups", self.page_groups); self.refresh_groups()
    def show_stats_tab(self): self._switch("stats", self.page_stats)
    def show_settings_tab(self): self._switch("settings", self.page_settings)

    def _switch(self, key, page):
        for p in [self.page_list, self.page_add, self.page_groups, self.page_stats, self.page_settings]:
            p.grid_forget()
        page.grid(row=0, column=1, sticky="nsew")
        self.set_active_style(key)

    def handle_manual_spend(self, client_id):
        success, left = db.spend_workout(client_id)
        if success:
            ui.show_toast(self, f"Тренировка списана. Остаток: {left}")
            self.refresh_list()
        else:
            ui.show_toast(self, "У клиента закончились тренировки!", "error")

    def handle_add_group(self):
        name, t = self.g_name_input.get(), self.g_time_input.get()
        if name and t:
            db.add_group(name, t)
            self.g_name_input.delete(0, 'end')
            self.g_time_input.delete(0, 'end')
            self.refresh_groups()

    def refresh_groups(self):
        for child in self.group_scroll.winfo_children(): child.destroy()
        for g in db.get_groups():
            ui.GroupRow(self.group_scroll, g, self.handle_delete_group).pack(fill="x", pady=5)

    def handle_delete_group(self, g_id, name):
        if messagebox.askyesno("Удаление", f"Удалить группу {name}?"):
            db.delete_group(g_id)
            self.refresh_groups()

    def show_client_info(self, client_id):
        client = db.get_client_by_id(client_id)
        history = db.get_attendance_history(client_id) # <--- Проверь этот вызов
        self.profile_window = ui.ClientProfileModal(self, client, history)

if __name__ == "__main__":
    app = GymApp()
    app.mainloop()