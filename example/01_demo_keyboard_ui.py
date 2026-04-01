'''!
* @file 01_demo_keyboard_ui.py
* @brief M10 触摸屏可视化 BLE 键盘演示脚本
* @details 本示例用于将 M10 设备模拟为蓝牙 BLE HID 键盘，
*         通过触摸屏可视化界面点击按键，实时发送按键事件到主机（如手机、电脑等）。
*         支持 Shift、CapsLock、Backspace、方向键等常用功能，
*         UI 针对 240x320 屏幕做了适配，适合嵌入式触控设备。
* @copyright Copyright (c) 2026 DFRobot Co.Ltd (http://www.dfrobot.com)
* @license The MIT License (MIT)
* @author [PLELES] (feng.yang@dfrobot.com)
* @version V1.0.0
* @date 2026-03-31
* @url https://github.com/DFRobot/M10_BLE_HID
'''

"""On-device touchscreen keyboard demo for M10."""

import asyncio                       #导入异步IO库
from concurrent.futures import TimeoutError as FutureTimeoutError
import threading                     #导入线程库
import sys                           #导入系统库 
import tkinter as tk                 #导入Tkinter库，用于创建图形用户界面
from pathlib import Path             #导入Path库，用于处理文件路径
from tkinter import messagebox       #导入消息框库

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from m10_keyboard import Keyboard


class KeyboardRuntime:
    def __init__(self, name="M10-Keyboard", confirm_pairing=None):
        self.name = name
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.keyboard = None
        self.connected = False
        self.confirm_pairing = confirm_pairing
        self._watch_task = None

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_forever()
        finally:
            pending = [t for t in asyncio.all_tasks(self.loop) if not t.done()]
            for task in pending:
                task.cancel()

            if pending:
                self.loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))

            self.loop.run_until_complete(self.loop.shutdown_asyncgens())
            self.loop.close()

    async def _async_start(self):
        try:
            self.keyboard = Keyboard(
                self.name,
                confirm_pairing=self.confirm_pairing,
            )
            await self.keyboard.start()
            print("1) HID application registered")
            print("2) Advertising started:", self.name)
            print("3) Pair from system Bluetooth")
            print("4) Confirm pairing on M10 screen if asked")
            print("5) Tap buttons on M10 to send keys")
            self._watch_task = asyncio.create_task(self._watch_connection())
        except Exception as e:
            # 捕获启动失败的异常并通知主线程UI
            print(f"Failed to start: {e}")
            self.loop.call_soon_threadsafe(
                self.on_error, f"BLE App failed to start:\n{str(e)}"
            )

    async def _watch_connection(self):
        try:
            # 加入超时机制，例如 60秒 连不上就报错
            await self.keyboard.connect(timeout_s=60)
            self.connected = True
            print("Connected: host is ready for key input")
            # 通过线程安全的方式更新 UI 状态
            self.loop.call_soon_threadsafe(self.on_connected_success)
        except Exception as e:
            print(f"Connection failed or timed out: {e}")
            self.loop.call_soon_threadsafe(
                self.on_error, f"Connection failed:\n{str(e)}"
            )

    # 给 Runtime 类增加回调方法，以便更新 UI
    def on_error(self, err_msg):
        pass

    def on_connected_success(self):
        pass

    async def _async_stop(self):
        if self._watch_task is not None and not self._watch_task.done():
            self._watch_task.cancel()
            await asyncio.gather(self._watch_task, return_exceptions=True)

        if self.keyboard is not None:
            await self.keyboard.stop()
            print("Stopped")

    def start(self):
        self.thread.start()
        return asyncio.run_coroutine_threadsafe(self._async_start(), self.loop)

    def send_key(self, key):
        if self.keyboard is None:
            return None
        return asyncio.run_coroutine_threadsafe(self.keyboard.press(key), self.loop)

    def stop(self):
        if not self.thread.is_alive():
            return

        try:
            future = asyncio.run_coroutine_threadsafe(self._async_stop(), self.loop)
            future.result(timeout=8)
        except FutureTimeoutError:
            future.cancel()
            try:
                future.result(timeout=1)
            except Exception:
                pass
        except Exception:
            pass
        try:
            self.loop.call_soon_threadsafe(self.loop.stop)
        except Exception:
            pass

        if self.thread.is_alive():
            self.thread.join(timeout=3)


class KeyboardApp:
    def __init__(self, root):
        self.root = root
        self.runtime = KeyboardRuntime(confirm_pairing=self.confirm_pairing)
        self.status_var = tk.StringVar(value="Starting BLE keyboard...")
        self.shift_latched = False
        self.caps_on = False
        self.shift_btn = None
        self.caps_btn = None
        self.shift_symbols = {
            "1": "!",
            "2": "@",
            "3": "#",
            "4": "$",
            "5": "%",
            "6": "^",
            "7": "&",
            "8": "*",
            "9": "(",
            "0": ")",
            "-": "_",
            "=": "+",
            "[": "{",
            "]": "}",
            "\\": "|",
            ";": ":",
            "'": '"',
            ",": "<",
            ".": ">",
            "/": "?",
            "`": "~",
        }

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.is_240x320_device = {screen_w, screen_h} == {240, 320}
        self.compact = self.is_240x320_device or screen_w <= 480 or screen_h <= 320

        self.root.title("M10 BLE Keyboard")
        if self.is_240x320_device:
            # Some 240x320 devices are orientation-locked; keep portrait window
            # and render a compact landscape-style keyboard inside it.
            self.root.geometry("240x320+0+0")
        else:
            self.root.geometry("320x240" if self.compact else "520x360")
        self.root.resizable(False, False)
        self.root.configure(bg="#f3f1ea")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._build_ui()
        self.runtime.start()
        self._refresh_status()

    def _build_ui(self):
        # 绑定 Runtime 的毁调函数，用于在底层出错或成功时更新界面的状态
        self.runtime.on_error = self.show_error
        self.runtime.on_connected_success = self.show_connected

        status_font = ("Arial", 7 if self.is_240x320_device else (8 if self.compact else 11))
        key_font = ("Arial", 6 if self.is_240x320_device else (8 if self.compact else 11), "bold")
        outer_pad = 4 if self.compact else 10

        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            font=status_font,
            bg="#f3f1ea",
            fg="#46545c",
            wraplength=300,
            justify="center",
        )
        status.pack(pady=(3, 4) if self.compact else (6, 8))

        keyboard_frame = tk.Frame(self.root, bg="#f3f1ea")
        keyboard_frame.pack(fill="both", expand=True, padx=outer_pad, pady=outer_pad)
        if self.is_240x320_device:
            self._build_landscape_compact_240x320(keyboard_frame, key_font)
        else:
            self._build_landscape_keyboard(keyboard_frame, key_font)

    def _build_landscape_compact_240x320(self, keyboard_frame, key_font):
        row1 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row1.pack(pady=0)
        for key in ["1", "2", "3", "4", "5"]:
            self._make_key_button(row1, key, width=2, font=key_font, height=1, pad=0)

        row2 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row2.pack(pady=0)
        for key in ["6", "7", "8", "9", "0"]:
            self._make_key_button(row2, key, width=2, font=key_font, height=1, pad=0)

        row3 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row3.pack(pady=0)
        for key in ["q", "w", "e", "r", "t"]:
            self._make_key_button(row3, key, width=2, font=key_font, height=1, pad=0)

        row4 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row4.pack(pady=0)
        for key in ["y", "u", "i", "o", "p"]:
            self._make_key_button(row4, key, width=2, font=key_font, height=1, pad=0)

        row5 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row5.pack(pady=0)
        for key in ["a", "s", "d", "f", "g"]:
            self._make_key_button(row5, key, width=2, font=key_font, height=1, pad=0)

        row6 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row6.pack(pady=0)
        for key in ["h", "j", "k", "l"]:
            self._make_key_button(row6, key, width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row6, "backspace", label="Bksp", width=2, font=key_font, height=1, pad=0)

        row7 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row7.pack(pady=0)
        self.shift_btn = self._make_key_button(row7, "shift", label="Shft", width=2, font=key_font, height=1, pad=0)
        for key in ["z", "x", "c", "v"]:
            self._make_key_button(row7, key, width=2, font=key_font, height=1, pad=0)

        row8 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row8.pack(pady=0)
        for key in ["b", "n", "m", ",", "."]:
            self._make_key_button(row8, key, width=2, font=key_font, height=1, pad=0)

        row9 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row9.pack(pady=0)
        self.caps_btn = self._make_key_button(row9, "capslock", label="Caps", width=3, font=key_font, height=1, pad=0)
        self._make_key_button(row9, "tab", label="Tab", width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row9, "esc", label="Esc", width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row9, "enter", label="Ent", width=2, font=key_font, height=1, pad=0)

        row10 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row10.pack(pady=0)
        self._make_key_button(row10, "space", label="Space", width=4, font=key_font, height=1, pad=0)
        self._make_key_button(row10, "left", label="<-", width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row10, "up", label="^", width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row10, "down", label="v", width=2, font=key_font, height=1, pad=0)
        self._make_key_button(row10, "right", label="->", width=2, font=key_font, height=1, pad=0)

        row11 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row11.pack(pady=0)
        for key in ["-", "=", "[", "]", "\\"]:
            self._make_key_button(row11, key, width=2, font=key_font, height=1, pad=0)

        row12 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row12.pack(pady=0)
        for key in [";", "'", "/"]:
            self._make_key_button(row12, key, width=2, font=key_font, height=1, pad=0)

        self._update_modifier_buttons()

    def _build_landscape_keyboard(self, keyboard_frame, key_font):
        row1 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row1.pack(pady=1)
        for key in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="]:
            self._make_key_button(row1, key, width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row1, "backspace", label="Bksp", width=4, font=key_font, height=1, pad=1)

        row2 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row2.pack(pady=1)
        self._make_key_button(row2, "tab", label="Tab", width=3, font=key_font, height=1, pad=1)
        for key in ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "[", "]", "\\"]:
            self._make_key_button(row2, key, width=2, font=key_font, height=1, pad=1)

        row3 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row3.pack(pady=1)
        self.caps_btn = self._make_key_button(row3, "capslock", label="Caps", width=4, font=key_font, height=1, pad=1)
        for key in ["a", "s", "d", "f", "g", "h", "j", "k", "l", ";", "'"]:
            self._make_key_button(row3, key, width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row3, "enter", label="Enter", width=4, font=key_font, height=1, pad=1)

        row4 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row4.pack(pady=1)
        self.shift_btn = self._make_key_button(row4, "shift", label="Shift", width=4, font=key_font, height=1, pad=1)
        for key in ["z", "x", "c", "v", "b", "n", "m", ",", ".", "/"]:
            self._make_key_button(row4, key, width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row4, "esc", label="Esc", width=3, font=key_font, height=1, pad=1)

        row5 = tk.Frame(keyboard_frame, bg="#f3f1ea")
        row5.pack(pady=1)
        self._make_key_button(row5, "space", label="Space", width=14, font=key_font, height=1, pad=1)
        self._make_key_button(row5, "left", label="<-", width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row5, "up", label="^", width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row5, "down", label="v", width=2, font=key_font, height=1, pad=1)
        self._make_key_button(row5, "right", label="->", width=2, font=key_font, height=1, pad=1)

        self._update_modifier_buttons()

    def _make_key_button(self, parent, key, label=None, width=6, font=("Arial", 11, "bold"), height=2, pad=3):
        btn = tk.Button(
            parent,
            text=label or key.upper(),
            width=width,
            height=height,
            font=font,
            command=lambda: self._on_key_tap(key),
        )
        btn.pack(side="left", padx=pad)
        return btn

    def _on_key_tap(self, key):
        if key == "shift":
            self.shift_latched = not self.shift_latched
            self._update_modifier_buttons()
            return

        if key == "capslock":
            self.runtime.send_key("capslock")
            self.caps_on = not self.caps_on
            self._update_modifier_buttons()
            return

        out_key = key
        if len(key) == 1 and key.isalpha():
            out_key = key.upper() if (self.shift_latched ^ self.caps_on) else key.lower()
        elif len(key) == 1 and self.shift_latched:
            out_key = self.shift_symbols.get(key, key)

        self.runtime.send_key(out_key)

    def _update_modifier_buttons(self):
        if self.shift_btn is not None:
            self.shift_btn.configure(relief=("sunken" if self.shift_latched else "raised"))
            self.shift_btn.configure(bg=("#d9e6f2" if self.shift_latched else "#f0f0f0"))
        if self.caps_btn is not None:
            self.caps_btn.configure(relief=("sunken" if self.caps_on else "raised"))
            self.caps_btn.configure(bg=("#d9e6f2" if self.caps_on else "#f0f0f0"))

    def _refresh_status(self):
        # 优化状态轮询更新
        if self.runtime.connected:
            self.status_var.set("Connected: tap keys to send input to the host")
        else:
            if not self.status_var.get().startswith("Error"):
                self.status_var.set("Advertising: pair from the computer first")
        self.root.after(300, self._refresh_status)

    # 增加用于处理底层反馈的 UI 方法
    def show_error(self, err_msg):
        self.status_var.set(f"Error! Application stopped.")
        # 弹出错误消息框
        messagebox.showerror("BLE Error", err_msg)

    def show_connected(self):
        self.status_var.set("Connected: tap keys to send input to the host")
    #这个函数弹出一个对话框，询问用户是否允许蓝牙设备配对，并返回用户的确认结果(点击确认或者取消)
    def confirm_pairing(self, device, passkey):
        result = {"approved": False}
        done = threading.Event()

        def ask_user():
            title = "Bluetooth Pairing"
            if passkey is None:
                message = "Allow pairing request from:\n{}".format(device)
            else:
                message = "Confirm passkey on host:\n{:06d}".format(passkey)
            result["approved"] = messagebox.askyesno(title, message, parent=self.root)
            done.set()

        self.root.after(0, ask_user)
        done.wait()
        return result["approved"]

    def on_close(self):
        self.root.quit()


def main():
    root = tk.Tk()
    app = KeyboardApp(root)

    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\nForce quit by user (Ctrl+C).")
    finally:
        app.runtime.stop()
        try:
            root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
