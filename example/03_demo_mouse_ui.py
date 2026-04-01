'''!
* @file 03_demo_mouse_ui.py
* @brief M10 触摸屏可视化 BLE 鼠标演示脚本
* @details 本示例用于将 M10 设备模拟为蓝牙 BLE HID 鼠标，
*         通过触摸屏可视化界面拖动和点击，实时发送鼠标事件到主机（如手机、电脑等）。
*         支持灵敏度调节、左右中键、滚轮等常用功能，
*         UI 针对 240x320 屏幕做了适配，适合嵌入式触控设备。
* @copyright Copyright (c) 2026 DFRobot Co.Ltd (http://www.dfrobot.com)
* @license The MIT License (MIT)
* @author [PLELES] (feng.yang@dfrobot.com)
* @version V1.0.0
* @date 2026-03-31
* @url https://github.com/DFRobot/M10_BLE_HID
'''

"""On-device touchscreen mouse demo for M10."""

import asyncio
from concurrent.futures import TimeoutError as FutureTimeoutError
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from m10_mouse import Mouse


class MouseRuntime:
    def __init__(self, name="M10-Mouse", confirm_pairing=None):
        self.name = name
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.mouse = None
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
        self.mouse = Mouse(self.name, confirm_pairing=self.confirm_pairing)
        await self.mouse.start()
        print("1) HID mouse application registered")
        print("2) Advertising started:", self.name)
        print("3) Pair from system Bluetooth")
        print("4) Confirm pairing on M10 screen if asked")
        print("5) Tap buttons on M10 to control the host mouse")
        self._watch_task = asyncio.create_task(self._watch_connection())

    async def _watch_connection(self):
        try:
            await self.mouse.connect()
            self.connected = True
            print("Connected: host is ready for mouse input")
        except asyncio.CancelledError:
            return
        except Exception as e:
            print(f"Connection failed or timed out: {e}")

    async def _async_stop(self):
        if self._watch_task is not None and not self._watch_task.done():
            self._watch_task.cancel()
            await asyncio.gather(self._watch_task, return_exceptions=True)

        if self.mouse is not None:
            await self.mouse.stop()
            print("Stopped")

    def start(self):
        self.thread.start()
        return asyncio.run_coroutine_threadsafe(self._async_start(), self.loop)

    def move(self, dx, dy):
        if self.mouse is None:
            return None
        return asyncio.run_coroutine_threadsafe(self.mouse.move(dx=dx, dy=dy), self.loop)

    def click(self, button):
        if self.mouse is None:
            return None
        return asyncio.run_coroutine_threadsafe(self.mouse.click(button), self.loop)

    def scroll(self, delta):
        if self.mouse is None:
            return None
        return asyncio.run_coroutine_threadsafe(self.mouse.scroll(delta), self.loop)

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


class MouseApp:
    def __init__(self, root):
        self.root = root
        self.runtime = MouseRuntime(confirm_pairing=self.confirm_pairing)
        self.status_var = tk.StringVar(value="Starting BLE mouse...")
        self.step_var = tk.IntVar(value=2)
        self._last_touch = None

        self.root.title("M10 Mouse")
        self.root.geometry("240x320")
        self.root.configure(bg="#eef2f3")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._build_ui()
        self.runtime.start()
        self._refresh_status()

    def _build_ui(self):
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Arial", 8),
            bg="#eef2f3",
            fg="#46545c",
            wraplength=220,
            justify="center",
        )
        status.pack(pady=(4, 3))

        top_bar = tk.Frame(self.root, bg="#eef2f3")
        top_bar.pack(fill="x", padx=8, pady=(0, 3))
        tk.Label(top_bar, text="Sens:", bg="#eef2f3", font=("Arial", 10, "bold")).pack(side="left", padx=(10, 4))
        tk.Button(top_bar, text="-", width=3, font=("Arial", 10, "bold"), command=lambda: self._adjust_sens(-1)).pack(side="left", padx=2)
        tk.Label(top_bar, textvariable=self.step_var, bg="#eef2f3", font=("Arial", 12, "bold"), width=2).pack(side="left")
        tk.Button(top_bar, text="+", width=3, font=("Arial", 10, "bold"), command=lambda: self._adjust_sens(1)).pack(side="left", padx=2)

        pad_frame = tk.Frame(self.root, bg="#eef2f3")
        pad_frame.pack(fill="x", padx=8, pady=4)

        self.pad = tk.Canvas(
            pad_frame,
            width=220,
            height=140,
            bg="#f8fafb",
            highlightthickness=2,
            highlightbackground="#c9d3d8",
        )
        self.pad.pack(fill="both", expand=True)
        self.pad.create_text(
            110,
            70,
            text="Touchpad\nDrag to move",
            font=("Arial", 10, "bold"),
            fill="#62737c",
            justify="center",
        )
        self.pad.bind("<ButtonPress-1>", self._on_touch_start)
        self.pad.bind("<B1-Motion>", self._on_touch_move)
        self.pad.bind("<ButtonRelease-1>", self._on_touch_end)

        btn_font = ("Arial", 10, "bold")
        
        click_row = tk.Frame(self.root, bg="#eef2f3")
        click_row.pack(pady=(6, 4))
        tk.Button(click_row, text="Left", width=6, height=2, font=btn_font, command=lambda: self.runtime.click("left")).pack(side="left", padx=2)
        tk.Button(click_row, text="Mid", width=5, height=2, font=btn_font, command=lambda: self.runtime.click("middle")).pack(side="left", padx=2)
        tk.Button(click_row, text="Right", width=6, height=2, font=btn_font, command=lambda: self.runtime.click("right")).pack(side="left", padx=2)

        scroll_row = tk.Frame(self.root, bg="#eef2f3")
        scroll_row.pack(pady=(4, 4))
        tk.Button(scroll_row, text="^ Scroll", width=8, height=1, font=btn_font, command=lambda: self.runtime.scroll(1)).pack(side="left", padx=4)
        tk.Button(scroll_row, text="v Scroll", width=8, height=1, font=btn_font, command=lambda: self.runtime.scroll(-1)).pack(side="left", padx=4)

    def _adjust_sens(self, delta):
        val = self.step_var.get() + delta
        if 1 <= val <= 10:
            self.step_var.set(val)

    def _button(self, parent, text, command, row, column):
        btn = tk.Button(parent, text=text, width=10, height=2, font=("Arial", 11, "bold"), command=command)
        btn.grid(row=row, column=column, padx=6, pady=6)
        return btn

    def _on_touch_start(self, event):
        self._last_touch = (event.x, event.y)

    def _on_touch_move(self, event):
        if self._last_touch is None:
            self._last_touch = (event.x, event.y)
            return

        last_x, last_y = self._last_touch
        scale = max(1, int(self.step_var.get()))
        dx = (event.x - last_x) * scale
        dy = (event.y - last_y) * scale
        self._last_touch = (event.x, event.y)

        if dx or dy:
            self.runtime.move(dx, dy)

    def _on_touch_end(self, _event):
        self._last_touch = None

    def _refresh_status(self):
        if self.runtime.connected:
            self.status_var.set("Connected: drag on the pad to move the host mouse")
        else:
            self.status_var.set("Advertising: pair from the computer first")
        self.root.after(300, self._refresh_status)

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
    app = MouseApp(root)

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
