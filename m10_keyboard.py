'''!
* @file m10_keyboard.py
* @brief High-level BLE HID keyboard wrapper.
* @details Provides async APIs to start/stop BLE service, wait for connection,
* and send keyboard key events for M10 devices.
* @copyright Copyright (c) 2026 DFRobot Co.Ltd (http://www.dfrobot.com)
* @license The MIT License (MIT)
* @author [PLELES] (feng.yang@dfrobot.com)
* @version V1.0.0
* @date 2026-3-31
* @url 
'''
from core.ble_hid_core import BleHidKbdCore
class Keyboard:
    """High-level BLE keyboard wrapper for end users."""
        
    def __init__(self, name="M10-Keyboard", confirm_pairing=None):
        """
        Initialize a high-level BLE keyboard object.
        @param name The Bluetooth device name, default is "M10-Keyboard".
        @param confirm_pairing Callback function for pairing confirmation. If None (default), pairing is automatically accepted without user confirmation.

        The confirm_pairing parameter allows you to provide a custom callback function to handle Bluetooth pairing confirmation. If you want the device to require user interaction (such as pressing a button or displaying a code) before accepting a pairing request, pass your function here. If left as None, the device will use the default behavior and accept all pairing requests automatically ("Just Works" mode).
        """
        self._core = BleHidKbdCore(
            device_name=name,
            confirm_pairing=confirm_pairing,
        )

    async def start(self):
        """Start the BLE service.
        @details Make the keyboard discoverable and connectable so a host can pair and connect.
        @return NONE.
        """
        await self._core.start()

    async def stop(self):
        """Stop the BLE service.
        @details Stop BLE advertising/service and disconnect any connected host.
        @return NONE.
        """
        await self._core.stop()

    async def connect(self, timeout_s=None):
        """Wait for a Bluetooth connection.
        @details Block until a host device is connected.
        @param timeout_s Timeout in seconds (NONE means wait forever).
        @return Keyboard object (self).
        @retval TimeoutError Raised when timeout is reached before connection.
        """
        await self._core.wait_connected(timeout_s=timeout_s)
        return self

    async def press(self, key, hold_s=0.08, modifier=0):
        """Press a key.
        @details Send one key press operation: key-down, short hold, then key-up.
        @param key Key to press.
        Key source location: core/keycodes.py
        @n - Single character, e.g. "a", "A", "1", "@"
        @n - Named key from SPECIAL_KEYS, e.g. "enter", "esc", "tab", "space", "left"
        @n - Raw tuple (base_modifier, keycode), e.g. (0x00, 0x04)
        @param hold_s Hold time before release (default 0.08).
        @param modifier Extra modifier bitmask (default 0).
        Modifier source location: core/keycodes.py
        @n - MOD_NONE:        0x00
        @n - MOD_LEFT_CTRL:   0x01
        @n - MOD_LEFT_SHIFT:  0x02
        @n - MOD_LEFT_ALT:    0x04
        @n - MOD_LEFT_META:   0x08
        @n - MOD_RIGHT_CTRL:  0x10
        @n - MOD_RIGHT_SHIFT: 0x20
        @n - MOD_RIGHT_ALT:   0x40
        @n - MOD_RIGHT_META:  0x80
        @return NONE.
        """
        await self._core.press(key, hold_s=hold_s, modifier=modifier)

    async def long_press(self, key, modifier=0):
        """Long press a key.
        @details Send key-down only (no automatic release).
        Use this for long-press behavior and call release() to key-up.
        @param key Key to press and hold.
        Key source location: core/keycodes.py
        @n - Single character, e.g. "a", "A", "1", "@"
        @n - Named key from SPECIAL_KEYS, e.g. "enter", "esc", "tab", "space", "left"
        @n - Raw tuple (base_modifier, keycode), e.g. (0x00, 0x04)
        @param modifier Extra modifier bitmask (default 0).
        Modifier source location: core/keycodes.py
        @n - MOD_NONE:        0x00
        @n - MOD_LEFT_CTRL:   0x01
        @n - MOD_LEFT_SHIFT:  0x02
        @n - MOD_LEFT_ALT:    0x04
        @n - MOD_LEFT_META:   0x08
        @n - MOD_RIGHT_CTRL:  0x10
        @n - MOD_RIGHT_SHIFT: 0x20
        @n - MOD_RIGHT_ALT:   0x40
        @n - MOD_RIGHT_META:  0x80
        @return NONE.
        """
        await self._core.long_press(key, modifier=modifier)

    async def release(self):
        """Release all keys.
        @details Release currently pressed key(s) by sending a key-up report.
        @return NONE.
        """
        await self._core.release()

