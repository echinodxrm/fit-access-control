import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime

class DashboardFrame(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        # Настройка сетки: одна колонка, две строки (карточки и графики)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Объект фигуры Matplotlib (создаем один раз)
        self.figure = plt.Figure(figsize=(10, 5), dpi=100, facecolor='#1a1a1a')
        self.canvas = None

        # --- ВЕРХНЯЯ ПАНЕЛЬ С КАРТОЧКАМИ (KPI) ---
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        # Словарь для быстрого доступа к лейблам карточек
        self.cards = {
            "online": self.create_card(self.header_frame, "В ЗАЛЕ", "0", "#3498db", 0),
            "revenue": self.create_card(self.header_frame, "ДОХОД (МЕСЯЦ)", "0 ₸", "#2ecc71", 1),
            "new_clients": self.create_card(self.header_frame, "НОВЫЕ (СЕГОДНЯ)", "+0", "#e67e22", 2),
            "load": self.create_card(self.header_frame, "НАГРУЗКА", "0%", "#9b59b6", 3)
        }

        # --- ОСНОВНАЯ ЗОНА ГРАФИКОВ ---
        self.main_charts_frame = ctk.CTkFrame(self, fg_color="#1a1a1a", corner_radius=15)
        self.main_charts_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        self.setup_canvas()

    def create_card(self, master, title, value, color, col):
        """Вспомогательный метод для создания красивой карточки KPI"""
        card = ctk.CTkFrame(master, fg_color="#2b2b2b", height=100, corner_radius=12)
        card.grid(row=0, column=col, padx=10, sticky="ew")
        master.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(card, text=title, font=("Arial", 11, "bold"), text_color="gray").pack(pady=(15, 0))
        lbl_value = ctk.CTkLabel(card, text=value, font=("Arial", 24, "bold"), text_color=color)
        lbl_value.pack(pady=(0, 15))
        return lbl_value

    def setup_canvas(self):
        """Инициализация холста для рисования графиков"""
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.main_charts_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def draw_pro_charts(self, revenue_data=None, hourly_data=None):
        """Отрисовка графиков на основе реальных данных из БД"""
        self.figure.clear()
        plt.style.use('dark_background')

        # 1. Левый график: ВЫРУЧКА ПО ДНЯМ (Line Chart)
        ax1 = self.figure.add_subplot(121)
        ax1.set_facecolor('#1a1a1a')
        
        if not revenue_data or len(revenue_data) == 0:
            days, vals = ["-"], [0]
        else:
            # Распаковка списка кортежей [(дата, сумма), ...] в два списка
            days, vals = zip(*revenue_data)

        ax1.fill_between(days, vals, color='#1f538d', alpha=0.2)
        ax1.plot(days, vals, color='#3498db', marker='o', linewidth=2, markersize=5)
        ax1.set_title("ВЫРУЧКА ПО ДНЯМ (7 ДН)", fontsize=9, fontweight='bold', pad=15)

        # 2. Правый график: ЗАГРУЗКА ПО ЧАСАМ (Bar Chart)
        ax2 = self.figure.add_subplot(122)
        ax2.set_facecolor('#1a1a1a')
        
        hours = ["08", "10", "12", "14", "16", "18", "20", "22"]
        visits = hourly_data if hourly_data and any(hourly_data) else [0]*8
        
        bars = ax2.bar(hours, visits, color='#1f538d', alpha=0.7, width=0.6)
        
        # Динамическая подсветка пика: ищем самый высокий столбец
        if any(visits):
            max_val = max(visits)
            for i, v in enumerate(visits):
                if v == max_val and v > 0:
                    bars[i].set_color('#e74c3c') # Красный для пика
        
        ax2.set_title("СРЕДНЯЯ ЗАГРУЗКА (ЧАСЫ)", fontsize=9, fontweight='bold', pad=15)

        # Общая косметика для графиков
        for ax in [ax1, ax2]:
            ax.tick_params(axis='both', which='major', labelsize=7)
            for spine in ax.spines.values(): 
                spine.set_visible(False) # Убираем рамки
            ax.grid(axis='y', linestyle='--', alpha=0.1)

        self.figure.tight_layout(pad=3.0)
        self.canvas.draw()

    def update_data(self, online, revenue_month, new_today, load_pct, rev_history=None, hour_history=None):
        """
        Главный метод обновления, который вызывается из main.py
        Принимает цифры для карточек и списки для графиков.
        """
        # Обновляем текстовые значения карточек
        self.cards["online"].configure(text=str(online))
        
        # Форматируем валюту: 150000 -> 150 000 ₸
        formatted_revenue = f"{int(revenue_month):,} ₸".replace(',', ' ')
        self.cards["revenue"].configure(text=formatted_revenue)
        
        self.cards["new_clients"].configure(text=f"+{new_today}")
        self.cards["load"].configure(text=f"{load_pct}%")

        # Перерисовываем графическую часть
        self.draw_pro_charts(rev_history, hour_history)