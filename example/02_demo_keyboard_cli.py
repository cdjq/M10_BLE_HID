'''!
* @file 02_demo_keyboard_cli.py
* @brief M10 BLE键盘命令行演示脚本
* @details 本示例用于将M10设备模拟为蓝牙BLE HID键盘，通过命令行输入任意文本，自动逐字发送到已配对的主机（如手机、电脑等）。
*         支持自定义输入内容，自动回车，适合青少儿编程教学、蓝牙键盘协议测试、交互实验等场景。
*         运行后会提示输入内容，3秒倒计时后自动切换焦点并发送，便于实际操作体验。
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

from m10_keyboard import Keyboard
async def main():
    print("Initializing BLE Keyboard (CLI Mode)...")
    kb = Keyboard("M10-CLI-Keyboard")
    started = False
    try:
        try:
            await kb.start()
            started = True
            print("BLE Service started. Advertising as 'M10-CLI-Keyboard'...")
        except Exception as e:
            print(f"Failed to start BLE service: {e}")
            return

        print("Waiting for Bluetooth connection from host (Timeout: 60s)...")
        try:
            await kb.connect(timeout_s=60)
            print("✅ Device connected successfully!")
        except Exception as e:
            print(f"Connection failed: {e}")
            return

        print("\n" + "="*45)
        print("⌨️  Interactive BLE Keyboard Demo")
        print(" - Type any text and press Enter to send it.")
        print(" - The program will close automatically after sending.")
        print("="*45 + "\n")

        # 获取当前的 asyncio 事件循环，用于非阻塞读取终端输入
        loop = asyncio.get_running_loop()

        while True:
            # 在终端获取你要发送的测试文本
            user_input = await loop.run_in_executor(None, input, ">>> 请输入你要向手机/电脑发送的字符 (输入 'exit' 退出): ")
            
            if user_input.strip().lower() == 'exit':
                break

            print("\n[!] 准备发送蓝牙按键指令！")
            print("[!] 请在此刻将焦点切换到你的手机测试页面或电脑的记事本上，等待 3 秒钟...")
            
            # 给你 3 秒钟时间去把鼠标光标由终端切走，切到主机的记事本里
            for i in range(3, 0, -1):
                print(f"倒计时 {i} 秒...")
                await asyncio.sleep(1)
                
            print("\n>>> 开始发送！")
            # 遍历用户输入的字符串，逐个作为按键发送
            for char in user_input:
                try:
                    await kb.press(char)
                    await asyncio.sleep(0.05) # 稍微停顿，防止发送过快导致宿主机丢失按键
                except Exception as e:
                    print(f"\n[!] Failed to send '{char}': {e}")
            
            # 模拟敲完一句话后按下回车键（根据需要可以注释掉这一段）
            try:
                await kb.press('enter')
            except Exception:
                pass
            
            print(">>> 发送完成了！你可以查看目标设备上的记事本内容。\n")
            # 发完后等一下，确保存留的时间够主机解析
            await asyncio.sleep(1)
    finally:
        if started:
            print("Stopping BLE Service...")
        try:
            await kb.stop()
            if started:
                print("BLE Service stopped. Goodbye!")
        except Exception as e:
            if started:
                print(f"Failed to stop BLE service cleanly: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nForce quit by user (Ctrl+C).")
