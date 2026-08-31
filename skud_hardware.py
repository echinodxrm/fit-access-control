import serial
import threading
import time
import config as cfg


class SkudController:
    def __init__(self):
        # берем настройки порта и скорости
        self.port = cfg.SERIAL_PORT
        self.baudrate = cfg.BAUD_RATE

        self.connection = None
        self.running = False

        self._connect()

    def _connect(self):
        # подключаемся к контроллеру через usb/serial
        try:
            self.connection = serial.Serial(self.port, self.baudrate, timeout=1)
            print(f"[SKUD] Подключено к {self.port}")
            return True
        except Exception as e:
            print(f"[SKUD] Ошибка подключения: {e}")
            self.connection = None
            return False

    def start(self, callback_success, callback_fail):
        # запускаем чтение карт в отдельном потоке
        self.running = True

        thread = threading.Thread(
            target=self._listen_loop,
            args=(callback_success, callback_fail),
            daemon=True
        )
        thread.start()

        print("[SKUD] RFID поток запущен")

    def _listen_loop(self, callback_success, callback_fail):
        # бесконечный цикл ожидания карты
        while self.running:

            # если связь пропала, пробуем подключиться каждые 3 секунды
            if not self.connection:
                time.sleep(3)
                self._connect()
                continue

            try:
                # если в порту есть данные, читаем их
                if self.connection.in_waiting > 0:
                    raw = self.connection.readline().decode(errors="ignore").strip()

                    if not raw:
                        continue

                    print(f"[RFID] UID: {raw}")

                    # отдаем считанный номер карты в основную программу
                    callback_success(raw)

            except Exception as e:
                print(f"[SKUD] Ошибка чтения: {e}")
                self.connection = None

            time.sleep(0.1)

    def open_lock(self):
        # отправляем команду 'O' на контроллер, чтобы открыть замок
        if self.connection and self.connection.is_open:
            try:
                self.connection.write(b'O')
                print("[SKUD] Дверь открыта")
            except Exception as e:
                print(f"[SKUD] Ошибка открытия: {e}")

    def stop(self):
        # выключаем чтение и закрываем порт
        self.running = False
        if self.connection:
            self.connection.close()