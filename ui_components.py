import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import math

# цвета
COLORS = {
    "bg": "#12141E",           # Очень темный фон (почти черный с синевой)
    "sidebar": "#181A26",      # Фон левой панели
    "card": "#1E202F",         # Базовый цвет карточек (как на референсе)
    "card_hover": "#252838",   # Цвет карточки при наведении
    "card_active": "#1A1C29",  # Цвет активной карточки
    
    "accent": "#00E5FF",       # Неоновый бирюзовый (Главный акцент)
    "accent_hover": "#00B8CC", # Темный бирюзовый
    "accent_light": "rgba(0, 229, 255, 0.15)",
    
    "purple": "#8A2BE2",       # Неоновый фиолетовый (Второстепенный акцент)
    "purple_hover": "#6A1CB3",
    
    "pink": "#FF3366",         # Неоновый розовый/красный (Для кнопок отмены/удаления)
    "pink_hover": "#CC2952",
    
    "success": "#00FF9D",      # Неоновый мятный (Вход разрешен)
    "danger": "#FF3366",       # Неоновый красный (Отказ, 0 тренировок)
    "warning": "#FFD500",      # Неоновый желтый (Осталась 1 тренировка)
    
    "text": "#FFFFFF",         # Чистый белый
    "subtext": "#8A8D9F",      # Приглушенный серо-голубой
    "border": "#2A2D3E"        # Цвет тонких разделителей
}

# Палитра для генерации случайных цветов аватарок (в неоновом стиле)
AVATAR_COLORS = ["#FF3366", "#8A2BE2", "#00FF9D", "#FFD500", "#00E5FF", "#FF718B"]

def get_avatar_color(name):
    """Возвращает стабильный цвет на основе длины и букв имени"""
    if not name: return AVATAR_COLORS[0]
    return AVATAR_COLORS[sum(ord(c) for c in name) % len(AVATAR_COLORS)]


# нотификации
class ToastNotification(ctk.CTkFrame):
    def __init__(self, master, message, type="success", duration=3000, **kwargs):
        color = COLORS["success"] if type == "success" else COLORS["danger"]
        super().__init__(master, fg_color=color, corner_radius=12, height=45, **kwargs)
        
        self.pack_propagate(False)
        self.place(relx=0.5, rely=0.05, anchor="n") 
        
        icon = "✓" if type == "success" else "✕"
        ctk.CTkLabel(self, text=f"{icon}  {message}", font=("Segoe UI", 14, "bold"), 
                     text_color="#12141E").place(relx=0.5, rely=0.5, anchor="center")
        
        self.after(duration, self.destroy)

def show_toast(master, message, type="success"):
    ToastNotification(master, message, type, width=300)


#circular
class CircularProgress(ctk.CTkFrame):
    def __init__(self, master, current, total, size=50, **kwargs):
        super().__init__(master, fg_color="transparent", width=size, height=size, **kwargs)
        self.pack_propagate(False)
        
        self.canvas = tk.Canvas(
            self, width=size, height=size, 
            bg=COLORS["card"], 
            highlightthickness=0, bd=0
        )
        self.canvas.place(x=0, y=0)

        thickness = 4
        padding = 4
        xy = (padding, padding, size - padding, size - padding)
        
        bg_arc = COLORS["border"] if current > 0 else "#2A1A24"
        self.canvas.create_arc(xy, start=0, extent=359.9, style="arc", outline=bg_arc, width=thickness)
        
        if total > 0 and current > 0:
            fg_arc = COLORS["accent"] if current > 2 else COLORS["warning"]
            extent = -(min(current / total, 1.0) * 360)
            self.canvas.create_arc(xy, start=90, extent=extent, style="arc", outline=fg_arc, width=thickness)

        txt_col = COLORS["text"] if current > 0 else COLORS["danger"]
        self.canvas.create_text(size/2, size/2, text=str(current), fill=txt_col, font=("Segoe UI", 14, "bold"))

    def bind(self, sequence=None, command=None, add=None):
        self.canvas.bind(sequence, command, add)
        super().bind(sequence, command, add)

#statcard
class StatCard(ctk.CTkFrame):
    def __init__(self, master, title, value, trend="+0%", is_positive=True, **kwargs):
        super().__init__(master, fg_color=COLORS["card"], corner_radius=18, height=120, **kwargs)
        self.pack_propagate(False)
        
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(inner, text=title.upper(), font=("Segoe UI", 12, "bold"), text_color=COLORS["subtext"]).pack(anchor="w")
        
        val_frame = ctk.CTkFrame(inner, fg_color="transparent")
        val_frame.pack(fill="x", pady=(10, 0))
        
        ctk.CTkLabel(val_frame, text=value, font=("Segoe UI", 28, "bold"), text_color=COLORS["text"]).pack(side="left")
        
        trend_color = COLORS["success"] if is_positive else COLORS["danger"]
        trend_icon = "↗" if is_positive else "↘"
        
        trend_badge = ctk.CTkFrame(val_frame, fg_color=COLORS["bg"], corner_radius=8, height=24)
        trend_badge.pack(side="right")
        trend_badge.pack_propagate(False)
        
        ctk.CTkLabel(trend_badge, text=f"{trend_icon} {trend}", font=("Segoe UI", 11, "bold"), 
                     text_color=trend_color).pack(padx=8, pady=2)



# client row
class ClientCard(ctk.CTkFrame):
    def __init__(self, master, client, on_info, on_spend, **kwargs):
        super().__init__(master, fg_color="transparent", height=80, corner_radius=16, **kwargs)
        self.pack_propagate(False)
        
        self.client_id = client["id"]
        workouts = client.get("workouts_left", 0)
        total_workouts = client.get("total_workouts", 12) 

        self.inner = ctk.CTkFrame(self, fg_color="transparent", corner_radius=16)
        self.inner.pack(fill="both", expand=True, padx=10, pady=2)

        fio = client.get("fio", "?")
        avatar_color = get_avatar_color(fio)
        self.avatar = ctk.CTkFrame(self.inner, width=46, height=46, corner_radius=23, fg_color=avatar_color)
        self.avatar.pack(side="left", padx=(15, 20))
        self.avatar.pack_propagate(False)
        ctk.CTkLabel(self.avatar, text=fio[0].upper(), font=("Segoe UI", 18, "bold"), text_color="#12141E").place(relx=0.5, rely=0.5, anchor="center")

        info = ctk.CTkFrame(self.inner, fg_color="transparent")
        info.pack(side="left", fill="y", pady=15)
        
        self.name_lbl = ctk.CTkLabel(info, text=fio, font=("Segoe UI", 15, "bold"), text_color=COLORS["text"], cursor="hand2")
        self.name_lbl.pack(anchor="w")
        self.name_lbl.bind("<Button-1>", lambda e: on_info(self.client_id)) 
        self.name_lbl.bind("<Enter>", lambda e: self.name_lbl.configure(text_color=COLORS["accent"]))
        self.name_lbl.bind("<Leave>", lambda e: self.name_lbl.configure(text_color=COLORS["text"]))

        ctk.CTkLabel(info, text=client.get("phone", "Нет телефона"), font=("Segoe UI", 12), text_color=COLORS["subtext"]).pack(anchor="w")

        group = client.get("group_name", "Общая")
        badge = ctk.CTkFrame(self.inner, fg_color=COLORS["bg"], corner_radius=8, border_width=1, border_color=COLORS["border"])
        badge.pack(side="left", padx=40)
        ctk.CTkLabel(badge, text=group[:15], font=("Segoe UI", 11, "bold"), text_color=COLORS["subtext"]).pack(padx=10, pady=4)

        right_area = ctk.CTkFrame(self.inner, fg_color="transparent")
        right_area.pack(side="right", padx=15, fill="y")

        self.progress = CircularProgress(right_area, current=workouts, total=total_workouts, size=50)
        self.progress.pack(side="right", padx=(15, 0)) 

        btn_spend = ctk.CTkButton(
            right_area, text="-1", width=40, height=40, corner_radius=12,
            fg_color=COLORS["sidebar"], text_color=COLORS["text"], 
            hover_color=COLORS["pink"], font=("Segoe UI", 16, "bold"),
            command=lambda: on_spend(self.client_id)
        )
        btn_spend.pack(side="right", padx=5)

        btn_topup = ctk.CTkButton(
            right_area, text="+", width=40, height=40, corner_radius=12,
            fg_color=COLORS["sidebar"], text_color=COLORS["accent"], 
            hover_color=COLORS["card_hover"], font=("Segoe UI", 16, "bold"),
            command=lambda: TopUpModal(self.winfo_toplevel(), self.client_id, fio, on_success=lambda: on_info(self.client_id)) 
        )
        btn_topup.pack(side="right", padx=5)

    def bind_hover(self, widget):
        widget.bind("<Enter>", lambda e: self.inner.configure(fg_color=COLORS["card_active"]))
        widget.bind("<Leave>", lambda e: self.inner.configure(fg_color="transparent"))
        for child in widget.winfo_children():
            if not isinstance(child, tk.Canvas) and child != self.name_lbl:
                self.bind_hover(child)

# modalka
class ClientProfileModal(ctk.CTkToplevel):
    def __init__(self, master, client_data, history_data, **kwargs):
        super().__init__(master, **kwargs)
        self.title("Профиль клиента")
        self.geometry("500x700") # Увеличил высоту для кнопки удаления
        self.configure(fg_color=COLORS["bg"])
        self.attributes("-topmost", True) 
        self.resizable(False, False)

        header = ctk.CTkFrame(self, fg_color=COLORS["sidebar"], corner_radius=0, height=180)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        fio = client_data.get("fio", "Без имени")
        avatar = ctk.CTkFrame(header, width=80, height=80, corner_radius=40, fg_color=get_avatar_color(fio))
        avatar.pack(pady=(20, 10))
        avatar.pack_propagate(False)
        ctk.CTkLabel(avatar, text=fio[0].upper(), font=("Segoe UI", 32, "bold"), text_color="#12141E").place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(header, text=fio, font=("Segoe UI", 20, "bold"), text_color=COLORS["text"]).pack()
        ctk.CTkLabel(header, text=f"📞 {client_data.get('phone', '—')}   |   ИИН: {client_data.get('iin', '—')}", font=("Segoe UI", 12), text_color=COLORS["subtext"]).pack()

        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.pack(fill="x", padx=30, pady=20)
        
        self.add_stat_col(info_frame, "Группа", client_data.get("group_name", "Общая"), "left")
        self.add_stat_col(info_frame, "Остаток", f"{client_data.get('workouts_left', 0)}", "center", COLORS["accent"])
        self.add_stat_col(info_frame, "Оплачено", f"{client_data.get('total_paid', 0):.0f} ₸", "right")

        ctk.CTkLabel(self, text="ИСТОРИЯ ПОСЕЩЕНИЙ", font=("Segoe UI", 12, "bold"), text_color=COLORS["subtext"]).pack(anchor="w", padx=30)
        
        history_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        history_scroll.pack(fill="both", expand=True, padx=20, pady=10)

        if not history_data:
            ctk.CTkLabel(history_scroll, text="Нет записей о посещениях", font=("Segoe UI", 13), text_color=COLORS["subtext"]).pack(pady=40)
        else:
            for record in history_data:
                row = ctk.CTkFrame(history_scroll, fg_color=COLORS["card"], height=50, corner_radius=12)
                row.pack(fill="x", pady=4)
                row.pack_propagate(False)
                
                ctk.CTkLabel(row, text="⚡", font=("Segoe UI", 16), text_color=COLORS["accent"]).pack(side="left", padx=15)
                ctk.CTkLabel(row, text=record.get("timestamp", "—"), font=("Segoe UI", 14, "bold"), text_color=COLORS["text"]).pack(side="left")
                ctk.CTkLabel(row, text="Списание", font=("Segoe UI", 12), text_color=COLORS["success"]).pack(side="right", padx=15)

        # --- КНОПКА УДАЛЕНИЯ ---
        self.btn_delete = ctk.CTkButton(
            self,
            text="УДАЛИТЬ КЛИЕНТА",
            fg_color="transparent",
            border_width=2,
            border_color=COLORS["pink"],
            text_color=COLORS["pink"],
            hover_color="#2A1A24",
            font=("Segoe UI", 13, "bold"),
            command=lambda: self.confirm_delete(master, client_data["id"], fio)
        )
        self.btn_delete.pack(side="bottom", pady=20, padx=30, fill="x")

    def confirm_delete(self, master, client_id, name):
        if messagebox.askyesno("Удаление", f"Вы уверены, что хотите полностью удалить клиента {name}?"):
            import database as db
            db.delete_client(client_id)
            show_toast(master, f"Клиент {name} удален", "danger")
            if hasattr(master, "refresh_list"):
                master.refresh_list()
            self.destroy()

    def add_stat_col(self, parent, title, value, side, color=COLORS["text"]):
        col = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=16)
        col.pack(side="left", expand=True, fill="x", padx=5)
        ctk.CTkLabel(col, text=title, font=("Segoe UI", 11), text_color=COLORS["subtext"]).pack(pady=(12, 0))
        ctk.CTkLabel(col, text=value, font=("Segoe UI", 16, "bold"), text_color=color).pack(pady=(0, 12))


# row
class GroupRow(ctk.CTkFrame):
    def __init__(self, master, group_data, on_delete, **kwargs):
        super().__init__(master, fg_color=COLORS["card"], height=70, corner_radius=16, **kwargs)
        self.pack_propagate(False)
        
        name = group_data["name"]
        icon_box = ctk.CTkFrame(self, width=46, height=46, corner_radius=14, fg_color=COLORS["purple"])
        icon_box.pack(side="left", padx=20)
        icon_box.pack_propagate(False)
        ctk.CTkLabel(icon_box, text="👥", font=("Segoe UI", 20)).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self, text=name.upper(), font=("Segoe UI", 15, "bold"), text_color=COLORS["text"]).pack(side="left", padx=10)
        ctk.CTkLabel(self, text=group_data.get("schedule", "ПН-СР-ПТ"), font=("Segoe UI", 13), text_color=COLORS["subtext"]).pack(side="left", padx=40)

        AppButton(self, text="Удалить", width=100, height=36, fg_color=COLORS["pink"], text_color="#FFFFFF",
                  hover_color=COLORS["pink_hover"], command=lambda: on_delete(group_data["id"], name)).pack(side="right", padx=20)


# =========================================================
# 🛠 БАЗОВЫЕ ЭЛЕМЕНТЫ
# =========================================================
class AppButton(ctk.CTkButton):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("height", 50)
        kwargs.setdefault("corner_radius", 14)
        kwargs.setdefault("fg_color", COLORS["accent"])
        kwargs.setdefault("hover_color", COLORS["accent_hover"])
        kwargs.setdefault("font", ("Segoe UI", 14, "bold"))
        kwargs.setdefault("text_color", "#12141E") 
        super().__init__(master, **kwargs)

class GhostButton(ctk.CTkButton):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("height", 50)
        kwargs.setdefault("corner_radius", 14)
        kwargs.setdefault("fg_color", "transparent")
        kwargs.setdefault("border_width", 2)
        kwargs.setdefault("border_color", COLORS["accent"])
        kwargs.setdefault("text_color", COLORS["accent"])
        kwargs.setdefault("hover_color", COLORS["card_active"])
        kwargs.setdefault("font", ("Segoe UI", 14, "bold"))
        super().__init__(master, **kwargs)

class AppEntry(ctk.CTkEntry):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("height", 50)
        kwargs.setdefault("corner_radius", 12)
        kwargs.setdefault("fg_color", COLORS["bg"])
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", COLORS["border"]) 
        kwargs.setdefault("text_color", COLORS["text"])
        kwargs.setdefault("placeholder_text_color", COLORS["subtext"])
        kwargs.setdefault("font", ("Segoe UI", 14))
        super().__init__(master, **kwargs)

class ModernSwitch(ctk.CTkSwitch):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("progress_color", COLORS["accent"])
        kwargs.setdefault("button_color", "#FFFFFF")
        kwargs.setdefault("button_hover_color", "#F3F4F6")
        kwargs.setdefault("font", ("Segoe UI", 13))
        kwargs.setdefault("text_color", COLORS["text"])
        super().__init__(master, **kwargs)


# =========================================================
# 💰 ОКНО ПОПОЛНЕНИЯ БАЛАНСА
# =========================================================
class TopUpModal(ctk.CTkToplevel):
    def __init__(self, master, client_id, client_name, on_success, **kwargs):
        super().__init__(master, **kwargs)
        self.title("Продление абонемента")
        self.geometry("400x450")
        self.configure(fg_color=COLORS["bg"])
        self.attributes("-topmost", True)
        self.resizable(False, False)
        
        self.client_id = client_id
        self.on_success = on_success

        ctk.CTkLabel(self, text=f"Пополнение: {client_name}", font=("Segoe UI", 18, "bold"), text_color=COLORS["text"]).pack(pady=(30, 20))

        self.workouts_entry = AppEntry(self, placeholder_text="Количество тренировок (например, 12)")
        self.workouts_entry.pack(fill="x", padx=40, pady=10)

        self.price_entry = AppEntry(self, placeholder_text="Сумма оплаты (₸)")
        self.price_entry.pack(fill="x", padx=40, pady=10)

        self.discount_entry = AppEntry(self, placeholder_text="Скидка в ₸ (необязательно)")
        self.discount_entry.pack(fill="x", padx=40, pady=10)

        AppButton(self, text="Пополнить баланс", command=self.save_topup).pack(fill="x", padx=40, pady=(30, 10))
        GhostButton(self, text="Отмена", command=self.destroy).pack(fill="x", padx=40)

    def save_topup(self):
        try:
            workouts = int(self.workouts_entry.get() or 0)
            price = float(self.price_entry.get() or 0)
            discount = float(self.discount_entry.get() or 0)
            final_price = max(0, price - discount) 
            
            if workouts > 0:
                import database as db
                db.top_up_client(self.client_id, workouts, final_price)
                self.on_success() 
                self.destroy()
            else:
                show_toast(self, "Введите количество тренировок!", "danger")
        except ValueError:
            show_toast(self, "Ошибка ввода цифр!", "danger")

# =========================================================
# 🔐 LOGIN WINDOW (Стиль: Cyberpunk / Minimalist)
# =========================================================
class LoginWindow(ctk.CTkToplevel):
    def __init__(self, on_success):
        super().__init__() # Это ВСЕГДА должно быть первой строкой
        
        self.on_success = on_success
        self.title("Security Check")
        self.geometry("400x550")
        self.configure(fg_color=COLORS["bg"])
        self.resizable(False, False)
        
        # Центрирование окна
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.winfo_screenheight() // 2) - (550 // 2)
        self.geometry(f"+{x}+{y}")

        self.attributes("-topmost", True)

        # --- ДИЗАЙН (рисуем всё здесь) ---
        
        # Иконка
        ctk.CTkLabel(self, text="🛡️", font=("Segoe UI", 80)).pack(pady=(60, 10))

        # Заголовок
        ctk.CTkLabel(
            self, 
            text="ADMIN ACCESS", 
            font=("Segoe UI", 24, "bold"), 
            text_color=COLORS["accent"]
        ).pack(pady=(10, 0))

        # Подзаголовок
        ctk.CTkLabel(
            self, 
            text="ENTER MASTER PASSWORD", 
            font=("Segoe UI", 11, "bold"), 
            text_color=COLORS["subtext"]
        ).pack(pady=(0, 30))

        # Поле ввода
        self.password_entry = AppEntry(self, placeholder_text="Password", show="●")
        self.password_entry.pack(fill="x", padx=50, pady=10)
        self.password_entry.focus()
        
        # Вход по нажатию Enter
        self.password_entry.bind("<Return>", lambda e: self.check_login())

        # Кнопка авторизации
        AppButton(self, text="AUTHORIZE", command=self.check_login).pack(fill="x", padx=50, pady=(30, 10))

        # Закрытие приложения при закрытии окна
        self.protocol("WM_DELETE_WINDOW", lambda: exit())

    # --- ЛОГИКА (только проверка) ---
    def check_login(self):
        import database as db
        import security.hash as pwd_manager 
        
        entered_pwd = self.password_entry.get()
        stored_hash = db.get_admin_password_hash() 
        
        if pwd_manager.check_password(entered_pwd, stored_hash):
            self.on_success() # Это разблокирует главное окно в main.py
            self.destroy()    # Закрывает окно входа
        else:
            # Визуальный фидбек при ошибке
            self.password_entry.configure(border_color=COLORS["danger"])
            show_toast(self, "ACCESS DENIED", "danger")
            self.password_entry.delete(0, 'end')