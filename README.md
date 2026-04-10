# M10_BLE_HID

This library is designed for the M10 hardware platform, providing BLE HID (Human Interface Device) functionality.
It allows the M10 to emulate two independent BLE HID devices (keyboard and mouse),
mainly for use in youth programming and creative education scenarios, making teaching and interactive experiments easier.

- [中文版](./README_CN.md)

## Table of Contents

* [Summary](#summary)
* [Installation](#installation)
* [Methods](#methods)
* [Compatibility](#compatibility)
* [History](#history)
* [Credits](#credits)


## Summary
This library provides a simple way to emulate a BLE HID keyboard and mouse on the M10 hardware platform.

## Installation
 To use this library,please install the M10_BLE_HID library to your M10 ,then run the following command:

Since the BlueZ version in the v0.4.1 image is 5.50 (too old), you should upgrade BlueZ to 5.66 first.

1. Install dependencies

```bash
apt update
apt install -y \
    build-essential \
    pkg-config \
    libdbus-1-dev \
    libglib2.0-dev \
    libudev-dev \
    libical-dev \
    libreadline-dev \
    libtool \
    autoconf \
    automake \
    wget \
    python3-docutils
```

2. Download and extract BlueZ 5.66

```bash
cd /usr/local/src
wget https://www.kernel.org/pub/linux/bluetooth/bluez-5.66.tar.xz
tar xf bluez-5.66.tar.xz
cd bluez-5.66
```

3. Configure, build, and install

```bash
make distclean 2>/dev/null || true

./configure \
    --prefix=/usr \
    --sysconfdir=/etc \
    --localstatedir=/var \
    --mandir=/usr/share/man \
    --with-systemdsystemunitdir=/lib/systemd/system \
    --enable-library \
    --enable-experimental

make -j$(nproc)
make install
ldconfig
```

4. Override bluetoothd startup path

```bash
mkdir -p /etc/systemd/system/bluetooth.service.d
cat >/etc/systemd/system/bluetooth.service.d/override.conf <<'EOF'
[Service]
ExecStart=
ExecStart=/usr/libexec/bluetooth/bluetoothd --experimental
EOF
```

5. Restart service

```bash
systemctl daemon-reload
systemctl restart bluetooth
```

6. Verify installation

```bash
ps -o pid,args -C bluetoothd
readlink -f /proc/$(pidof bluetoothd)/exe
/usr/libexec/bluetooth/bluetoothd -v
```

If the output is similar to:

```text
/usr/libexec/bluetooth/bluetoothd --experimental
/usr/libexec/bluetooth/bluetoothd
5.66
```

BlueZ upgrade is successful.

To prevent enumerated Bluetooth audio devices from interfering with BLE HID functionality, disable them first:

1. Stop them immediately (effective for the current session)

```bash
systemctl --user stop pulseaudio.service
systemctl --user stop pulseaudio.socket
```

2. Disable them from starting at boot

```bash
systemctl --user disable pulseaudio.service
systemctl --user disable pulseaudio.socket
```

3. Prevent other components from restarting them

```bash
systemctl --user mask pulseaudio.service
systemctl --user mask pulseaudio.socket
```

```python
python3 -m pip install dbus-next
python3 -u M10_BLE_HID/examples/01_demo_cli.py
python3 -u M10_BLE_HID/examples/02_simple_mouse_demo.py
```


if you want to use M10 for visual interaction,just like operating a real keyboard and mouse.
```python
python3 -u M10_BLE_HID/examples/03_demo_mouse_ui.py
python3 -u M10_BLE_HID/examples/04_demo_keyboard_ui.py
```

## Methods
### Keyboard API

```python
class Keyboard:

    def __init__(self, name="M10-Keyboard", confirm_pairing=None):
        """
        Initialize a high-level BLE keyboard object.
        @param name The Bluetooth device name, default is "M10-Keyboard".
        @param confirm_pairing Callback function for pairing confirmation. If None (default), pairing is automatically accepted without user confirmation.

        The confirm_pairing parameter allows you to provide a custom callback function to handle Bluetooth pairing confirmation. If you want the device to require user interaction (such as pressing a button or displaying a code) before accepting a pairing request, pass your function here. If left as None, the device will use the default behavior and accept all pairing requests automatically ("Just Works" mode).
        """

    async def start(self, confirm_pairing=None):
        """Start the BLE service.
        @details Make the keyboard discoverable and connectable so a host can pair and connect.
        @return NONE.
        """

    async def stop(self):
        """Stop the BLE service.
        @details Stop BLE advertising/service and disconnect any connected host.
        @return NONE.
        """

    async def connect(self, timeout_s=None):
        """Wait for a Bluetooth connection.
        @details Block until a host device is connected.
        @param timeout_s Timeout in seconds (NONE means wait forever).
        @return Keyboard object (self).
        @retval TimeoutError Raised when timeout is reached before connection.
        """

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

    async def release(self):
        """Release all keys.
        @details Release currently pressed key(s) by sending a key-up report.
        @return NONE.
        """
```

### Mouse API

```python
class Mouse:

        def __init__(self, name="M10-Mouse", confirm_pairing=None):
        """
        Initialize a high-level BLE mouse object.
        @param name The Bluetooth device name, default is "M10-Mouse".
        @param confirm_pairing Callback function for pairing confirmation. If None (default), pairing is automatically accepted without user confirmation.

        The confirm_pairing parameter allows you to provide a custom callback function to handle Bluetooth pairing confirmation. If you want the device to require user interaction (such as pressing a button or displaying a code) before accepting a pairing request, pass your function here. If left as None, the device will use the default behavior and accept all pairing requests automatically ("Just Works" mode).
        """

    async def start(self):
        """Start the BLE service.
        @details Make the mouse discoverable and connectable so a host can pair and connect.
        @return NONE.
        """

    async def stop(self):
        """Stop the BLE service.
        @details Stop BLE advertising/service and make the device non-connectable.
        @return NONE.
        """

    async def connect(self):
        """Wait for the mouse to connect.
        @details Block until a host connection is established.
        @return Mouse object (self).
        """

    async def move(self, dx=0, dy=0):
        """Move the mouse.
        @details Send a relative mouse movement report to the host.
        @param dx Horizontal delta, valid range [-127, 127]
        (positive: right, negative: left; out-of-range values are clamped).
        @param dy Vertical delta, valid range [-127, 127]
        (positive: down, negative: up; out-of-range values are clamped).
        @return NONE.
        """

    async def scroll(self, delta):
        """Scroll the mouse.
        @details Send a wheel scroll report to the host.
        @param delta Wheel delta, valid range [-127, 127]
        (out-of-range values are clamped; positive/negative direction depends on host settings).
        @return NONE.
        """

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

    async def release(self, button=None):
        """Release a button.
        @details Release one pressed button, or release all buttons when button is NONE.
        @param button The button to release, or NONE for all buttons.
        @return NONE.
        """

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
```
##  Compatibility
| Platform | Work Well | Work Wrong | Untested | Remarks |
|----------|-----------|------------|----------|---------|
| M10 | √ |  || | |


## History
- 2026/03/31 - Version 1.0.0 released.

## Credits
Written by PLELES (feng.yang@dfrobot.com),2026.(Welcome to our [website](https://www.dfrobot.com/))