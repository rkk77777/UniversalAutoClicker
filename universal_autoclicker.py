import json
import os
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox
from pynput import keyboard, mouse

APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "UniversalAutoClicker"
CONFIG_FILE = APP_DIR / "settings.json"

class AutoTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Universal AutoClicker")
        self.root.geometry("780x760")
        self.root.minsize(720, 680)
        self.mouse_ctl = mouse.Controller()
        self.key_ctl = keyboard.Controller()
        self.capture_target = None
        self.bind_vars = {}
        self.stop_events = {}
        self.running = {"click": False, "tap": False, "hold": False}
        self.status_labels = {}
        self.last_hotkey_time = {}
        self.build_ui()
        self.load_settings()
        self.listener = keyboard.Listener(on_press=self.on_key_press)
        self.listener.start()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def build_ui(self):
        try: ttk.Style().theme_use("clam")
        except tk.TclError: pass
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="UNIVERSAL AUTOCLICKER", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Интервалы, зажатия и горячие клавиши", font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 10))
        self.make_click_section(outer)
        self.make_key_section(outer)
        self.make_hold_section(outer)
        bottom = ttk.Frame(outer); bottom.pack(fill="x", pady=(12, 0))
        ttk.Button(bottom, text="Сохранить настройки", command=self.save_settings).pack(side="left")
        ttk.Button(bottom, text="Остановить всё", command=self.stop_all).pack(side="left", padx=8)
        ttk.Label(bottom, text="Настройки сохраняются автоматически при закрытии.", foreground="#555").pack(side="right")

    def section(self, parent, title):
        f = ttk.LabelFrame(parent, text=title, padding=9); f.pack(fill="x", pady=5); return f

    def time_fields(self, parent, defaults):
        fields = {}
        row = ttk.Frame(parent); row.pack(anchor="w", pady=2)
        for label, key, default in zip(("ч", "мин", "сек", "мс"), ("hours", "minutes", "seconds", "ms"), defaults):
            ttk.Label(row, text=label).pack(side="left", padx=(6, 2))
            var = tk.StringVar(value=str(default))
            ttk.Entry(row, textvariable=var, width=6).pack(side="left")
            fields[key] = var
        return fields

    def bind_row(self, parent, action):
        row = ttk.Frame(parent); row.pack(fill="x", pady=(6, 0))
        ttk.Label(row, text="Бинд запуска/остановки:").pack(side="left")
        var = tk.StringVar(value="Не назначен")
        self.bind_vars[action] = var
        ttk.Button(row, textvariable=var, command=lambda a=action: self.start_capture(a)).pack(side="left", padx=8)
        ttk.Label(row, text="Нажми сюда, затем нужную клавишу.", foreground="#666").pack(side="left")

    def make_click_section(self, parent):
        f = self.section(parent, "1. Автокликер")
        r = ttk.Frame(f); r.pack(anchor="w")
        ttk.Label(r, text="Кнопка мыши:").pack(side="left")
        self.click_button = tk.StringVar(value="ЛКМ")
        ttk.Combobox(r, textvariable=self.click_button, values=["ЛКМ", "ПКМ"], state="readonly", width=8).pack(side="left", padx=8)
        ttk.Label(f, text="Интервал между кликами:").pack(anchor="w", pady=(6, 0))
        self.click_time = self.time_fields(f, (0, 0, 0, 100))
        self.bind_row(f, "click"); self.add_status(f, "click")

    def make_key_section(self, parent):
        f = self.section(parent, "2. Автонажатие клавиши")
        r = ttk.Frame(f); r.pack(anchor="w")
        ttk.Label(r, text="Клавиша:").pack(side="left")
        self.tap_key = tk.StringVar(value="a"); ttk.Entry(r, textvariable=self.tap_key, width=12).pack(side="left", padx=8)
        ttk.Label(f, text="Интервал между нажатиями:").pack(anchor="w", pady=(6, 0))
        self.tap_time = self.time_fields(f, (0, 0, 1, 0))
        self.bind_row(f, "tap"); self.add_status(f, "tap")

    def make_hold_section(self, parent):
        f = self.section(parent, "3. Периодическое зажатие клавиши")
        r = ttk.Frame(f); r.pack(anchor="w")
        ttk.Label(r, text="Клавиша для зажатия:").pack(side="left")
        self.hold_key = tk.StringVar(value="w"); ttk.Entry(r, textvariable=self.hold_key, width=12).pack(side="left", padx=8)
        ttk.Label(f, text="Повторять зажатие каждые:").pack(anchor="w", pady=(6, 0))
        self.hold_interval = self.time_fields(f, (0, 0, 5, 0))
        ttk.Label(f, text="Длительность одного зажатия:").pack(anchor="w", pady=(5, 0))
        self.hold_duration = self.time_fields(f, (0, 0, 1, 0))
        self.bind_row(f, "hold"); self.add_status(f, "hold")

    def add_status(self, parent, action):
        row = ttk.Frame(parent); row.pack(fill="x", pady=(6, 0))
        lab = ttk.Label(row, text="● Выключено", foreground="#a33"); lab.pack(side="left")
        ttk.Button(row, text="Запустить / остановить", command=lambda a=action: self.toggle(a)).pack(side="right")
        self.status_labels[action] = lab

    def start_capture(self, action):
        self.capture_target = action
        self.bind_vars[action].set("Нажми клавишу…")

    @staticmethod
    def key_name(key):
        if isinstance(key, keyboard.KeyCode):
            return key.char.lower() if key.char else None
        return str(key).replace("Key.", "").lower()

    def on_key_press(self, key):
        name = self.key_name(key)
        if self.capture_target:
            action = self.capture_target
            self.capture_target = None
            if name:
                self.root.after(0, lambda: self.set_binding(action, name))
            return
        if not name: return
        for action, var in list(self.bind_vars.items()):
            if var.get().lower() == name:
                now = __import__("time").monotonic()
                if now - self.last_hotkey_time.get(action, 0) > 0.35:
                    self.last_hotkey_time[action] = now
                    self.root.after(0, lambda a=action: self.toggle(a))

    def set_binding(self, action, name):
        # Не допускаем один и тот же бинд для нескольких функций.
        for other, var in self.bind_vars.items():
            if other != action and var.get().lower() == name.lower():
                messagebox.showwarning("Бинд уже занят", "Эта клавиша уже назначена другой функции. Выбери другую.")
                self.bind_vars[action].set("Не назначен")
                self.save_settings()
                return
        self.bind_vars[action].set(name)
        self.save_settings()

    def get_ms(self, fields):
        try:
            vals = [int(fields[k].get()) for k in ("hours", "minutes", "seconds", "ms")]
            if any(v < 0 for v in vals): raise ValueError
            h, m, s, ms = vals
            return max(1, (((h * 60 + m) * 60 + s) * 1000 + ms))
        except ValueError:
            raise ValueError("Время должно быть задано целыми неотрицательными числами.")

    def parse_key(self, value):
        value = value.strip().lower()
        special = {"space": keyboard.Key.space, "enter": keyboard.Key.enter, "tab": keyboard.Key.tab,
                   "shift": keyboard.Key.shift, "ctrl": keyboard.Key.ctrl, "alt": keyboard.Key.alt,
                   "esc": keyboard.Key.esc, "backspace": keyboard.Key.backspace,
                   "up": keyboard.Key.up, "down": keyboard.Key.down, "left": keyboard.Key.left, "right": keyboard.Key.right}
        if value in special: return special[value]
        if len(value) == 1: return value
        raise ValueError("Для обычной клавиши введи один символ; спецклавиши: space, enter, tab, shift, ctrl, alt, esc, backspace, up, down, left, right.")

    def toggle(self, action):
        self.stop(action) if self.running.get(action) else self.start(action)

    def start(self, action):
        try:
            if action == "click":
                interval = self.get_ms(self.click_time) / 1000
                button = mouse.Button.left if self.click_button.get() == "ЛКМ" else mouse.Button.right
                target = lambda stop: self.click_loop(stop, interval, button)
            elif action == "tap":
                interval = self.get_ms(self.tap_time) / 1000
                key = self.parse_key(self.tap_key.get())
                target = lambda stop: self.tap_loop(stop, interval, key)
            else:
                interval = self.get_ms(self.hold_interval) / 1000
                duration = self.get_ms(self.hold_duration) / 1000
                key = self.parse_key(self.hold_key.get())
                if duration > interval: raise ValueError("Длительность зажатия не должна превышать интервал повтора.")
                target = lambda stop: self.hold_loop(stop, interval, duration, key)
        except Exception as exc:
            messagebox.showerror("Ошибка настроек", str(exc)); return
        self.save_settings()
        stop = threading.Event(); self.stop_events[action] = stop
        self.set_status(action, True)
        threading.Thread(target=target, args=(stop,), daemon=True).start()

    def click_loop(self, stop, interval, button):
        while not stop.is_set():
            try: self.mouse_ctl.click(button)
            except Exception: break
            if stop.wait(interval): break
        self.finish("click")

    def tap_loop(self, stop, interval, key):
        while not stop.is_set():
            try: self.key_ctl.press(key); self.key_ctl.release(key)
            except Exception: break
            if stop.wait(interval): break
        self.finish("tap")

    def hold_loop(self, stop, interval, duration, key):
        while not stop.is_set():
            pressed = False
            try:
                self.key_ctl.press(key); pressed = True
                stop.wait(duration)
            except Exception: pass
            finally:
                if pressed:
                    try: self.key_ctl.release(key)
                    except Exception: pass
            if stop.is_set(): break
            if stop.wait(max(0, interval - duration)): break
        self.finish("hold")

    def finish(self, action):
        self.root.after(0, lambda: self.set_status(action, False))

    def set_status(self, action, active):
        self.running[action] = active
        self.status_labels[action].configure(text="● Включено" if active else "● Выключено", foreground="#187a35" if active else "#a33")

    def stop(self, action):
        event = self.stop_events.get(action)
        if event: event.set()
        self.set_status(action, False)

    def stop_all(self):
        for action in ("click", "tap", "hold"): self.stop(action)

    def fields_to_dict(self, fields): return {k: v.get() for k, v in fields.items()}
    def dict_to_fields(self, fields, data):
        for k, var in fields.items():
            if k in data: var.set(str(data[k]))

    def save_settings(self):
        data = {
            "click_button": self.click_button.get(), "click_time": self.fields_to_dict(self.click_time),
            "tap_key": self.tap_key.get(), "tap_time": self.fields_to_dict(self.tap_time),
            "hold_key": self.hold_key.get(), "hold_interval": self.fields_to_dict(self.hold_interval),
            "hold_duration": self.fields_to_dict(self.hold_duration),
            "bindings": {k: v.get() for k, v in self.bind_vars.items()}
        }
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            if hasattr(self, "save_button"): pass
        except Exception as exc:
            messagebox.showerror("Не удалось сохранить", str(exc))

    def load_settings(self):
        if not CONFIG_FILE.exists(): return
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            self.click_button.set(data.get("click_button", "ЛКМ"))
            self.dict_to_fields(self.click_time, data.get("click_time", {}))
            self.tap_key.set(data.get("tap_key", "a")); self.dict_to_fields(self.tap_time, data.get("tap_time", {}))
            self.hold_key.set(data.get("hold_key", "w")); self.dict_to_fields(self.hold_interval, data.get("hold_interval", {}))
            self.dict_to_fields(self.hold_duration, data.get("hold_duration", {}))
            for action, value in data.get("bindings", {}).items():
                if action in self.bind_vars: self.bind_vars[action].set(value)
        except Exception as exc:
            messagebox.showwarning("Настройки", f"Не удалось прочитать сохранённые настройки: {exc}")

    def close(self):
        self.save_settings(); self.stop_all()
        try: self.listener.stop()
        except Exception: pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoTool(root)
    root.mainloop()
