'''!
* @file 04_simple_mouse_demo.py
* @brief M10 BLE鼠标最简命令行演示脚本
* @details 本示例用于将 M10 设备模拟为蓝牙 BLE HID 鼠标，
*         通过命令行输入简单指令，演示鼠标移动、点击、滚轮等基本功能。
* @copyright Copyright (c) 2026 DFRobot Co.Ltd (http://www.dfrobot.com)
* @license The MIT License (MIT)
* @author [PLELES] (feng.yang@dfrobot.com)
* @version V1.0.0
* @date 2026-03-31
* @url https://github.com/DFRobot/M10_BLE_HID
'''

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from m10_mouse import Mouse

async def simple_mouse_demo():
    # Initialize the mouse
    mouse = Mouse(name="SimpleMouse")
    started = False

    try:
        # Start the mouse service
        print("Starting mouse service...")
        await mouse.start()
        started = True

        # Wait for the mouse to connect
        print("Waiting for connection...")
        await mouse.connect()
        print("Mouse connected!")

        print("""
可用命令格式：
  move x y      —— 鼠标移动，x为水平，y为垂直（如 move 10 -5）
  scroll delta  —— 鼠标滚轮，delta为滚动量（如 scroll 3）
  click button  —— 鼠标点击，button为left/middle/right（如 click left）
  quit          —— 退出程序
""")

        loop = asyncio.get_running_loop()
        while True:
            print("\nEnter command (move x y, scroll delta, click button, quit): ")
            user_input = await loop.run_in_executor(None, input)
            user_input = user_input.strip().lower()

            if user_input == "quit":
                break

            parts = user_input.split()
            if not parts:
                continue

            command = parts[0]
            try:
                if command == "move" and len(parts) == 3:
                    dx = int(parts[1])
                    dy = int(parts[2])
                    await mouse.move(dx=dx, dy=dy)
                    print(f"Moved mouse by ({dx}, {dy})")
                elif command == "scroll" and len(parts) == 2:
                    delta = int(parts[1])
                    await mouse.scroll(delta=delta)
                    print(f"Scrolled by {delta}")
                elif command == "click" and len(parts) == 2:
                    button = parts[1]
                    await mouse.click(button=button)
                    print(f"Clicked {button} button")
                else:
                    print("Invalid command format.")
            except ValueError:
                print("Invalid number format.")
            except KeyError as e:
                print(e)
            except Exception as e:
                print(f"Error executing command: {e}")

    finally:
        if started:
            # Stop the mouse service
            print("Stopping mouse service...")
            try:
                await mouse.stop()
                print("Mouse service stopped. Goodbye!")
            except Exception as e:
                print(f"Failed to stop mouse service cleanly: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(simple_mouse_demo())
    except KeyboardInterrupt:
        print("\nForce quit by user (Ctrl+C).")