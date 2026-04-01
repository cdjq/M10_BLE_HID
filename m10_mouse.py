'''!
* @file m10_mouse.py
* @brief High-level BLE HID mouse wrapper.
* @details Provides async APIs to start/stop BLE service, wait for connection,
* and send mouse move/scroll/button events for M10 devices.
* @copyright Copyright (c) 2026 DFRobot Co.Ltd (http://www.dfrobot.com)
* @license The MIT License (MIT)
* @author [PLELES] (feng.yang@dfrobot.com)
* @version V1.0.0
* @date 2026-3-31
* @url 
'''
from core.ble_hid_core import BleHidMouseCore

class Mouse:
    """High-level BLE mouse wrapper for end users."""

    def __init__(self, name="M10-Mouse", confirm_pairing=None):
        """
        Initialize a high-level BLE mouse object.
        @param name The Bluetooth device name, default is "M10-Mouse".
        @param confirm_pairing Callback function for pairing confirmation. If None (default), pairing is automatically accepted without user confirmation.

        The confirm_pairing parameter allows you to provide a custom callback function to handle Bluetooth pairing confirmation. If you want the device to require user interaction (such as pressing a button or displaying a code) before accepting a pairing request, pass your function here. If left as None, the device will use the default behavior and accept all pairing requests automatically ("Just Works" mode).
        """
        self._core = BleHidMouseCore(
            device_name=name,
            confirm_pairing=confirm_pairing,
        )

    async def start(self):
        """Start the BLE service.
        @details Make the mouse discoverable and connectable so a host can pair and connect.
        @return NONE.
        """
        await self._core.start()

    async def stop(self):
        """Stop the BLE service.
        @details Stop BLE advertising/service and make the device non-connectable.
        @return NONE.
        """
        await self._core.stop()

    async def connect(self):
        """Wait for the mouse to connect.
        @details Block until a host connection is established.
        @return Mouse object (self).
        """
        await self._core.wait_connected()
        return self


    async def move(self, dx=0, dy=0):
        """Move the mouse.
        @details Send a relative mouse movement report to the host.
        @param dx Horizontal delta, valid range [-127, 127]
        (positive: right, negative: left; out-of-range values are clamped).
        @param dy Vertical delta, valid range [-127, 127]
        (positive: down, negative: up; out-of-range values are clamped).
        @return NONE.
        """
        await self._core.move(dx=dx, dy=dy)

    async def scroll(self, delta):
        """Scroll the mouse.
        @details Send a wheel scroll report to the host.
        @param delta Wheel delta, valid range [-127, 127]
        (out-of-range values are clamped; positive/negative direction depends on host settings).
        @return NONE.
        """
        await self._core.scroll(delta)

    async def press(self, button="left"):
        """Press and hold a button.
        @details Press and hold a mouse button (no automatic release).
        Use this for long-press or drag operations. Call release() to unpress.
        @param button The button to press and hold:
        @n - left: Left button
        @n - middle: Middle button
        @n - right: Right button
        @return NONE.
        """
        await self._core.press(button)

    async def release(self, button=None):
        """Release a button.
        @details Release one pressed button, or release all buttons when button is NONE.
        @param button The button to release, or NONE for all buttons.
        @return NONE.
        """
        await self._core.release(button)

    async def click(self, button="left", hold_s=0.08):
        """Single-click a button.
        @details Perform one click: press down and then release automatically.
        @param button The button to single-click:
        @n - left: Left button
        @n - middle: Middle button
        @n - right: Right button
        @param hold_s Time to hold before release (default 0.08).
        @return NONE.
        """
        await self._core.click(button, hold_s=hold_s)
