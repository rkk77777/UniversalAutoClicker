import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from pynput import keyboard, mouse

# Universal AutoClicker — Windows
# Install: py -m pip install pynput

class AutoTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Universal AutoClicker")
        self.root.geometry("760x700")
        self.root.minsize(700, 640)

        self.mouse_ctl = mouse.Controller()
        self.key_ctl = keyboard.Controller()
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()

        self.capture_target = None
        self.bind_vars = {}
        self.actions = {}
        self.stop_events = {}
        self.running = {}
        self.widgets = {}

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="UNIVERSAL AUTOCLICKER",
                  font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Настрой интервалы, назначь бинды и запускай нужные действия.",
                  font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        self.make_click_section(outer)
        self.make_key_section(outer)
        self.make_hold_section(outer)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x", pady=(14, 0))
        ttk.Button(bottom, text="Остановить всё", command=self.stop_all).pack(side="left")
        ttk.Label(bottom, text="Бинды работают, пока программа открыта.",
                  foreground="#555").pack(side="right")

    def section(self, parent, title):
        frame = ttk.LabelFrame(parent, text=title, padding=10)
        frame.pack(fill="x", pady=6)
        return frame

    def time_fields(self, parent, prefix, defaults=(0, 0, 0, 100)):
        labels = [("ч", "hours"), ("мин", "minutes"), ("сек", "seconds"), ("мс", "ms")]
        vars_ = {}
        row = ttk.Frame(parent)
        row.pack(anchor="w", pady=3)
        for label, unit in labels:
            ttk.Label(row, text=label).pack(side="left", padx=(7, 2))
            var = tk.StringVar(value=str(defaults[["hours","minutes","seconds","ms"].index(unit)]))
            ent = ttk.Entry(row, textvariable=var, width=6)
            ent.pack(side="left")
            vars_[unit] = var
        return vars_

    def get_ms(self, fields):
        try:
            h = max(0, int(fields["hours"].get()))
            m = max(0, int(fields["minutes"].get()))
            s = max(0, int(fields["seconds"].get()))
            ms = max(0, int(fields["ms"].get()))
            total = (((h * 60) + m) * 60 + s) * 1000 + ms
            return max(1, total)
        except ValueError:
            raise ValueError("В полях времени должны быть целые числа.")

    def bind_row(self, parent, action_id):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(7, 0))
        ttk.Label(row, text="Бинд запуска:").pack(side="left")
        var = tk.StringVar(value="Не назначен")
        self.bind_vars[action_id] = var
        btn = ttk.Button(row, textvariable=var,
                         command=lambda a=action_id: self.start_capture(a))
        btn.pack(side="left", padx=8)
        ttk.Label(row, text="Нажми поле, затем нужную клавишу.",
                  foreground="#666").pack(side="left")
        self.widgets[action_id] = btn

    def make_click_section(self, parent):
        f = self.section(parent, "1. Автокликер")
        row = ttk.Frame(f); row.pack(anchor="w")
        ttk.Label(row, text="Кнопка мыши:").pack(side="left")
        self.click_button = tk.StringVar(value="ЛКМ")
        ttk.Combobox(row, textvariable=self.click_button, values=["ЛКМ", "ПКМ"],
                     state="readonly", width=8).pack(side="left", padx=8)
        ttk.Label(f, text="Интервал между кликами:").pack(anchor="w", pady=(8, 0))
        self.click_time = self.time_fields(f, "click", (0, 0, 0, 100))
        self.bind_row(f, "click")
        self.add_status(f, "click")

    def make_key_section(self, parent):
        f = self.section(parent, "2. Автонажатие клавиши")
        row = ttk.Frame(f); row.pack(anchor="w")
        ttk.Label(row, text="Клавиша:").pack(side="left")
        self.tap_key = tk.StringVar(value="a")
        ttk.Entry(row, textvariable=self.tap_key, width=12).pack(side="left", padx=8)
        ttk.Label(f, text="Интервал между нажатиями:").pack(anchor="w", pady=(8, 0))
        self.tap_time = self.time_fields(f, "tap", (0, 0, 1, 0))
        self.bind_row(f, "tap")
        self.add_status(f, "tap")

    def make_hold_section(self, parent):
        f = self.section(parent, "3. Периодическое зажатие клавиши")
        row = ttk.Frame(f); row.pack(anchor="w")
        ttk.Label(row, text="Клавиша:").pack(side="left")
        self.hold_key = tk.StringVar(value="w")
        ttk.Entry(row, textvariable=self.hold_key, width=12).pack(side="left", padx=8)

        ttk.Label(f, text="Повторять зажатие каждые:").pack(anchor="w", pady=(8, 0))
        self.hold_interval = self.time_fields(f, "hold_interval", (0, 0, 5, 0))
        ttk.Label(f, text="Длительность одного зажатия:").pack(anchor="w", pady=(6, 0))
        self.hold_duration = self.time_fields(f, "hold_duration", (0, 0, 1, 0))
        self.bind_row(f, "hold")
        self.add_status(f, "hold")

    def add_status(self, parent, action_id):
        row = ttk.Frame(parent); row.pack(fill="x", pady=(7, 0))
        status = ttk.Label(row, text="● Выключено", foreground="#a33")
        status.pack(side="left")
        ttk.Button(row, text="Запустить / остановить",
                   command=lambda a=action_id: self.toggle(a)).pack(side="right")
        self.status_labels = getattr(self, "status_labels", {})
        self.status_labels[action_id] = status

    def start_capture(self, action_id):
        self.capture_target = action_id
        self.bind_vars[action_id].set("Нажми клавишу…")

    def key_name(self, key):
        if isinstance(key, keyboard.KeyCode):
            return key.char.lower() if key.char else None
        return str(key).replace("Key.", "").lower()

    def on_key_press(self, key):
        name = self.key_name(key)
        if self.capture_target:
            target = self.capture_target
            self.capture_target = None
            self.root.after(0, lambda: self.bind_vars[target].set(name or str(key)))
            return
        for action_id, var in list(self.bind_vars.items()):
            if var.get().lower() == (name or "").lower():
                self.root.after(0, lambda a=action_id: self.toggle(a))

    def toggle(self, action_id):
        if self.running.get(action_id, False):
            self.stop(action_id)
        else:
            self.start(action_id)

    def start(self, action_id):
        try:
            if action_id == "click":
                interval = self.get_ms(self.click_time) / 1000
                button = mouse.Button.left if self.click_button.get() == "ЛКМ" else mouse.Button.right
                worker = lambda stop: self.click_loop(stop, interval, button)
            elif action_id == "tap":
                interval = self.get_ms(self.tap_time) / 1000
                key = self.parse_key(self.tap_key.get())
                worker = lambda stop: self.tap_loop(stop, interval, key)
            else:
                interval = self.get_ms(self.hold_interval) / 1000
                duration = self.get_ms(self.hold_duration) / 1000
                key = self.parse_key(self.hold_key.get())
                if duration > interval:
                    raise ValueError("Длительность зажатия не должна быть больше интервала повтора.")
                worker = lambda stop: self.hold_loop(stop, interval, duration, key)
        except Exception as e:
            messagebox.showerror("Ошибка настроек", str(e))
            return

        stop = threading.Event()
        self.stop_events[action_id] = stop
        self.running[action_id] = True
        self.set_status(action_id, True)
        threading.Thread(target=worker, args=(stop,), daemon=True).start()

    def parse_key(self, value):
        value = value.strip()
        if not value:
            raise ValueError("Укажи клавишу.")
        special = {
            "space": keyboard.Key.space, "enter": keyboard.Key.enter,
            "tab": keyboard.Key.tab, "shift": keyboard.Key.shift,
            "ctrl": keyboard.Key.ctrl, "alt": keyboard.Key.alt,
            "esc": keyboard.Key.esc, "backspace": keyboard.Key.backspace,
            "up": keyboard.Key.up, "down": keyboard.Key.down,
            "left": keyboard.Key.left, "right": keyboard.Key.right
        }
        if value.lower() in special:
            return special[value.lower()]
        if len(value) == 1:
            return value.lower()
        raise ValueError("Для спецклавиш используй: space, enter, tab, shift, ctrl, alt, esc, backspace, up, down, left, right. Для обычных — один символ.")

    def wait(self, stop, seconds):
        return stop.wait(seconds)

    def click_loop(self, stop, interval, button):
        while not stop.is_set():
            try:
                self.mouse_ctl.click(button)
            except Exception:
                break
            if self.wait(stop, interval): break
        self.finish_from_thread("click")

    def tap_loop(self, stop, interval, key):
        while not stop.is_set():
            try:
                self.key_ctl.press(key)
                self.key_ctl.release(key)
            except Exception:
                break
            if self.wait(stop, interval): break
        self.finish_from_thread("tap")

    def hold_loop(self, stop, interval, duration, key):
        while not stop.is_set():
            try:
                self.key_ctl.press(key)
                if self.wait(stop, duration):
                    self.key_ctl.release(key)
                    break
                self.key_ctl.release(key)
            except Exception:
                try: self.key_ctl.release(key)
                except Exception: pass
                break
            if self.wait(stop, max(0, interval - duration)): break
        self.finish_from_thread("hold")

    def finish_from_thread(self, action_id):
        self.root.after(0, lambda: self.set_status(action_id, False))

    def set_status(self, action_id, active):
        self.running[action_id] = active
        if action_id in self.status_labels:
            self.status_labels[action_id].configure(
                text="● Включено" if active else "● Выключено",
                foreground="#187a35" if active else "#a33"
            )

    def stop(self, action_id):
        event = self.stop_events.get(action_id)
        if event:
            event.set()
        self.set_status(action_id, False)

    def stop_all(self):
        for action_id in ("click", "tap", "hold"):
            self.stop(action_id)

    def close(self):
        self.stop_all()
        try:
            self.listener.stop()
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoTool(root)
    root.mainloop()
