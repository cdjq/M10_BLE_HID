"""Combined BLE HID profile implementations for keyboard and mouse."""

import asyncio
from types import SimpleNamespace

from dbus_next import Variant
from dbus_next.constants import PropertyAccess
from dbus_next.service import ServiceInterface, dbus_property, method

from .keycodes import KEY_NONE, MOD_NONE

HID_SERVICE_UUID          = "00001812-0000-1000-8000-00805f9b34fb"
BATTERY_SERVICE_UUID      = "0000180f-0000-1000-8000-00805f9b34fb"
DEVICE_INFO_SERVICE_UUID  = "0000180a-0000-1000-8000-00805f9b34fb"

HID_INFORMATION_UUID      = "00002a4a-0000-1000-8000-00805f9b34fb"
REPORT_MAP_UUID           = "00002a4b-0000-1000-8000-00805f9b34fb"
HID_CONTROL_POINT_UUID    = "00002a4c-0000-1000-8000-00805f9b34fb"
REPORT_UUID               = "00002a4d-0000-1000-8000-00805f9b34fb"
PROTOCOL_MODE_UUID        = "00002a4e-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_UUID        = "00002a19-0000-1000-8000-00805f9b34fb"
MANUFACTURER_NAME_UUID    = "00002a29-0000-1000-8000-00805f9b34fb"
PNP_ID_UUID               = "00002a50-0000-1000-8000-00805f9b34fb"
REPORT_REFERENCE_DESC_UUID = "00002908-0000-1000-8000-00805f9b34fb"

KEYBOARD_REPORT_MAP = bytes([
    0x05, 0x01, 0x09, 0x06, 0xA1, 0x01,
    0x85, 0x01, 0x05, 0x07, 0x19, 0xE0,
    0x29, 0xE7, 0x15, 0x00, 0x25, 0x01,
    0x75, 0x01, 0x95, 0x08, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x08, 0x81, 0x01,
    0x95, 0x06, 0x75, 0x08, 0x15, 0x00,
    0x25, 0x65, 0x05, 0x07, 0x19, 0x00,
    0x29, 0x65, 0x81, 0x00, 0xC0,
])

BUTTON_NONE   = 0x00
BUTTON_LEFT   = 0x01
BUTTON_RIGHT  = 0x02
BUTTON_MIDDLE = 0x04

MOUSE_REPORT_MAP = bytes([
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01,
    0x09, 0x01, 0xA1, 0x00, 0x05, 0x09,
    0x19, 0x01, 0x29, 0x03, 0x15, 0x00,
    0x25, 0x01, 0x95, 0x03, 0x75, 0x01,
    0x81, 0x02, 0x95, 0x01, 0x75, 0x05,
    0x81, 0x01, 0x05, 0x01, 0x09, 0x30,
    0x09, 0x31, 0x09, 0x38, 0x15, 0x81,
    0x25, 0x7F, 0x75, 0x08, 0x95, 0x03,
    0x81, 0x06, 0xC0, 0xC0,
])


def _get_offset(options):
    if options and "offset" in options:
        return int(options["offset"].value)
    return 0


def _slice_bytes(data, offset):
    if offset < 0:
        return b""
    return bytes(data[offset:])


def _build_input_report(modifier=MOD_NONE, *keys):
    keycodes = list(keys[:6])
    while len(keycodes) < 6:
        keycodes.append(KEY_NONE)
    return bytes([modifier, 0x00] + keycodes)


def _clamp_signed_byte(value):
    return max(-127, min(127, int(value)))


def _build_mouse_report(buttons=BUTTON_NONE, dx=0, dy=0, wheel=0):
    return bytes([
        buttons & 0x07,
        _clamp_signed_byte(dx) & 0xFF,
        _clamp_signed_byte(dy) & 0xFF,
        _clamp_signed_byte(wheel) & 0xFF,
    ])


def _encode_button(button):
    if isinstance(button, int):
        return button & 0x07
    mapping = {
        "left": BUTTON_LEFT,
        "right": BUTTON_RIGHT,
        "middle": BUTTON_MIDDLE,
    }
    normalized = str(button).strip().lower()
    if normalized not in mapping:
        raise KeyError("unsupported mouse button: {!r}".format(button))
    return mapping[normalized]


class GattService(ServiceInterface):
    def __init__(self, uuid, path):
        super().__init__("org.bluez.GattService1")
        self.uuid = uuid
        self.path = path

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return self.uuid

    @dbus_property(access=PropertyAccess.READ)
    def Primary(self) -> "b":
        return True

    @dbus_property(access=PropertyAccess.READ)
    def Includes(self) -> "ao":
        return []


class GattCharacteristic(ServiceInterface):
    def __init__(self, uuid, service_path, flags, descriptors=None):
        super().__init__("org.bluez.GattCharacteristic1")
        self.uuid = uuid
        self.service_path = service_path
        self.flags = flags
        self.descriptors = descriptors or []

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return self.uuid

    @dbus_property(access=PropertyAccess.READ)
    def Service(self) -> "o":
        return self.service_path

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> "as":
        return self.flags

    @dbus_property(access=PropertyAccess.READ)
    def Descriptors(self) -> "ao":
        return self.descriptors


class KeyboardPaths:
    APP_PATH = "/com/example/hidapp"
    ADV_PATH = "/com/example/hidadv0"
    AGENT_PATH = "/com/example/hidagent0"
    HID_SERVICE_PATH = APP_PATH + "/service0"
    BATTERY_SERVICE_PATH = APP_PATH + "/service1"
    DEVICE_INFO_SERVICE_PATH = APP_PATH + "/service2"
    HID_INFO_PATH = HID_SERVICE_PATH + "/char0"
    REPORT_MAP_PATH = HID_SERVICE_PATH + "/char1"
    PROTOCOL_MODE_PATH = HID_SERVICE_PATH + "/char2"
    INPUT_REPORT_PATH = HID_SERVICE_PATH + "/char3"
    CONTROL_POINT_PATH = HID_SERVICE_PATH + "/char4"
    REPORT_REF_DESC_PATH = INPUT_REPORT_PATH + "/desc0"
    BATTERY_LEVEL_PATH = BATTERY_SERVICE_PATH + "/char0"
    MANUFACTURER_NAME_PATH = DEVICE_INFO_SERVICE_PATH + "/char0"
    PNP_ID_PATH = DEVICE_INFO_SERVICE_PATH + "/char1"


class MousePaths:
    APP_PATH = "/com/example/hidmouseapp"
    ADV_PATH = "/com/example/hidmouseadv0"
    AGENT_PATH = "/com/example/hidmouseagent0"
    HID_SERVICE_PATH = APP_PATH + "/service0"
    BATTERY_SERVICE_PATH = APP_PATH + "/service1"
    DEVICE_INFO_SERVICE_PATH = APP_PATH + "/service2"
    HID_INFO_PATH = HID_SERVICE_PATH + "/char0"
    REPORT_MAP_PATH = HID_SERVICE_PATH + "/char1"
    PROTOCOL_MODE_PATH = HID_SERVICE_PATH + "/char2"
    INPUT_REPORT_PATH = HID_SERVICE_PATH + "/char3"
    CONTROL_POINT_PATH = HID_SERVICE_PATH + "/char4"
    REPORT_REF_DESC_PATH = INPUT_REPORT_PATH + "/desc0"
    BATTERY_LEVEL_PATH = BATTERY_SERVICE_PATH + "/char0"
    MANUFACTURER_NAME_PATH = DEVICE_INFO_SERVICE_PATH + "/char0"
    PNP_ID_PATH = DEVICE_INFO_SERVICE_PATH + "/char1"


class KeyboardState:
    def __init__(self):
        self.connected = False
        self.protocol_mode = b"\x01"


class MouseState:
    def __init__(self):
        self.connected = False
        self.protocol_mode = b"\x01"
        self.buttons = BUTTON_NONE


class KeyboardHIDInformationCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(HID_INFORMATION_UUID, KeyboardPaths.HID_SERVICE_PATH, ["read"])
        self.value = b"\x11\x01\x00\x02"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class KeyboardReportMapCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(REPORT_MAP_UUID, KeyboardPaths.HID_SERVICE_PATH, ["read"])

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(KEYBOARD_REPORT_MAP, _get_offset(options))


class KeyboardProtocolModeCharacteristic(GattCharacteristic):
    def __init__(self, state):
        super().__init__(PROTOCOL_MODE_UUID, KeyboardPaths.HID_SERVICE_PATH, ["read", "write-without-response"])
        self.state = state

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.state.protocol_mode, _get_offset(options))

    @method()
    def WriteValue(self, value: "ay", options: "a{sv}"):
        self.state.protocol_mode = bytes(value)


class KeyboardInputReportCharacteristic(GattCharacteristic):
    def __init__(self, state):
        super().__init__(REPORT_UUID, KeyboardPaths.HID_SERVICE_PATH, ["read", "notify"], [KeyboardPaths.REPORT_REF_DESC_PATH])
        self.state = state
        self.value = _build_input_report()
        self.notifying = False

    @dbus_property(access=PropertyAccess.READ)
    def Value(self) -> "ay":
        return self.value

    @dbus_property(access=PropertyAccess.READ)
    def Notifying(self) -> "b":
        return self.notifying

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))

    def set_report(self, value):
        self.value = value
        self.emit_properties_changed({"Value": self.value})

    async def key_down(self, modifier=MOD_NONE, *keys):
        self.set_report(_build_input_report(modifier, *keys))

    async def key_up(self):
        self.set_report(_build_input_report())

    async def send_keypress(self, modifier, keycode, hold_s=0.08):
        await self.key_down(modifier, keycode)
        await asyncio.sleep(hold_s)
        await self.key_up()

    @method()
    def StartNotify(self):
        if self.notifying:
            return
        self.notifying = True
        self.state.connected = True
        self.emit_properties_changed({"Notifying": self.notifying})

    @method()
    def StopNotify(self):
        if not self.notifying:
            return
        self.notifying = False
        self.state.connected = False
        self.emit_properties_changed({"Notifying": self.notifying})


class KeyboardHIDControlPointCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(HID_CONTROL_POINT_UUID, KeyboardPaths.HID_SERVICE_PATH, ["write-without-response"])

    @method()
    def WriteValue(self, value: "ay", options: "a{sv}"):
        pass


class KeyboardReportReferenceDescriptor(ServiceInterface):
    def __init__(self):
        super().__init__("org.bluez.GattDescriptor1")
        self.value = b"\x01\x01"

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return REPORT_REFERENCE_DESC_UUID

    @dbus_property(access=PropertyAccess.READ)
    def Characteristic(self) -> "o":
        return KeyboardPaths.INPUT_REPORT_PATH

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> "as":
        return ["read"]

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class KeyboardBatteryLevelCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(BATTERY_LEVEL_UUID, KeyboardPaths.BATTERY_SERVICE_PATH, ["read"])
        self.value = bytes([95])

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class KeyboardManufacturerNameCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(MANUFACTURER_NAME_UUID, KeyboardPaths.DEVICE_INFO_SERVICE_PATH, ["read"])
        self.value = b"DFRobot"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class KeyboardPnPIdCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(PNP_ID_UUID, KeyboardPaths.DEVICE_INFO_SERVICE_PATH, ["read"])
        self.value = b"\x02\x5e\x04\x34\x12\x00\x01"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class KeyboardObjectManager(ServiceInterface):
    def __init__(self, input_report):
        super().__init__("org.freedesktop.DBus.ObjectManager")
        self.input_report = input_report

    @method()
    def GetManagedObjects(self) -> "a{oa{sa{sv}}}":
        p = KeyboardPaths
        return {
            p.HID_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", HID_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}},
            p.HID_INFO_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", HID_INFORMATION_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.REPORT_MAP_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", REPORT_MAP_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.PROTOCOL_MODE_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", PROTOCOL_MODE_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read", "write-without-response"])}} ,
            p.INPUT_REPORT_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", REPORT_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read", "notify"]), "Descriptors": Variant("ao", [p.REPORT_REF_DESC_PATH]), "Value": Variant("ay", self.input_report.value), "Notifying": Variant("b", self.input_report.notifying)}} ,
            p.REPORT_REF_DESC_PATH: {"org.bluez.GattDescriptor1": {"UUID": Variant("s", REPORT_REFERENCE_DESC_UUID), "Characteristic": Variant("o", p.INPUT_REPORT_PATH), "Flags": Variant("as", ["read"])}} ,
            p.CONTROL_POINT_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", HID_CONTROL_POINT_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["write-without-response"])}} ,
            p.BATTERY_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", BATTERY_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}} ,
            p.BATTERY_LEVEL_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", BATTERY_LEVEL_UUID), "Service": Variant("o", p.BATTERY_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.DEVICE_INFO_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", DEVICE_INFO_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}} ,
            p.MANUFACTURER_NAME_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", MANUFACTURER_NAME_UUID), "Service": Variant("o", p.DEVICE_INFO_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.PNP_ID_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", PNP_ID_UUID), "Service": Variant("o", p.DEVICE_INFO_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
        }


class MouseHIDInformationCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(HID_INFORMATION_UUID, MousePaths.HID_SERVICE_PATH, ["read"])
        self.value = b"\x11\x01\x00\x02"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class MouseReportMapCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(REPORT_MAP_UUID, MousePaths.HID_SERVICE_PATH, ["read"])

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(MOUSE_REPORT_MAP, _get_offset(options))


class MouseProtocolModeCharacteristic(GattCharacteristic):
    def __init__(self, state):
        super().__init__(PROTOCOL_MODE_UUID, MousePaths.HID_SERVICE_PATH, ["read", "write-without-response"])
        self.state = state

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.state.protocol_mode, _get_offset(options))

    @method()
    def WriteValue(self, value: "ay", options: "a{sv}"):
        self.state.protocol_mode = bytes(value)


class MouseInputReportCharacteristic(GattCharacteristic):
    def __init__(self, state):
        super().__init__(REPORT_UUID, MousePaths.HID_SERVICE_PATH, ["read", "notify"], [MousePaths.REPORT_REF_DESC_PATH])
        self.state = state
        self.value = _build_mouse_report()
        self.notifying = False

    @dbus_property(access=PropertyAccess.READ)
    def Value(self) -> "ay":
        return self.value

    @dbus_property(access=PropertyAccess.READ)
    def Notifying(self) -> "b":
        return self.notifying

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))

    def set_report(self, value):
        self.value = value
        self.emit_properties_changed({"Value": self.value})

    async def send_report(self, buttons=None, dx=0, dy=0, wheel=0):
        if buttons is None:
            buttons = self.state.buttons
        self.state.buttons = buttons
        self.set_report(_build_mouse_report(buttons, dx, dy, wheel))

    async def move(self, dx=0, dy=0, wheel=0):
        await self.send_report(dx=dx, dy=dy, wheel=wheel)
        await asyncio.sleep(0.03)
        await self.send_report(dx=0, dy=0, wheel=0)

    async def press(self, button):
        buttons = self.state.buttons | _encode_button(button)
        await self.send_report(buttons=buttons)

    async def release(self, button=None):
        if button is None:
            buttons = BUTTON_NONE
        else:
            buttons = self.state.buttons & (~_encode_button(button) & 0x07)
        await self.send_report(buttons=buttons)

    async def click(self, button="left", hold_s=0.08):
        await self.press(button)
        await asyncio.sleep(hold_s)
        await self.release(button)

    async def scroll(self, delta):
        await self.move(wheel=delta)

    @method()
    def StartNotify(self):
        if self.notifying:
            return
        self.notifying = True
        self.state.connected = True
        self.emit_properties_changed({"Notifying": self.notifying})

    @method()
    def StopNotify(self):
        if not self.notifying:
            return
        self.notifying = False
        self.state.connected = False
        self.emit_properties_changed({"Notifying": self.notifying})


class MouseHIDControlPointCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(HID_CONTROL_POINT_UUID, MousePaths.HID_SERVICE_PATH, ["write-without-response"])

    @method()
    def WriteValue(self, value: "ay", options: "a{sv}"):
        pass


class MouseReportReferenceDescriptor(ServiceInterface):
    def __init__(self):
        super().__init__("org.bluez.GattDescriptor1")
        self.value = b"\x00\x01"

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> "s":
        return REPORT_REFERENCE_DESC_UUID

    @dbus_property(access=PropertyAccess.READ)
    def Characteristic(self) -> "o":
        return MousePaths.INPUT_REPORT_PATH

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> "as":
        return ["read"]

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class MouseBatteryLevelCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(BATTERY_LEVEL_UUID, MousePaths.BATTERY_SERVICE_PATH, ["read"])
        self.value = bytes([95])

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class MouseManufacturerNameCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(MANUFACTURER_NAME_UUID, MousePaths.DEVICE_INFO_SERVICE_PATH, ["read"])
        self.value = b"DFRobot"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class MousePnPIdCharacteristic(GattCharacteristic):
    def __init__(self):
        super().__init__(PNP_ID_UUID, MousePaths.DEVICE_INFO_SERVICE_PATH, ["read"])
        self.value = b"\x02\x5e\x04\x34\x12\x00\x01"

    @method()
    def ReadValue(self, options: "a{sv}") -> "ay":
        return _slice_bytes(self.value, _get_offset(options))


class MouseObjectManager(ServiceInterface):
    def __init__(self, input_report):
        super().__init__("org.freedesktop.DBus.ObjectManager")
        self.input_report = input_report

    @method()
    def GetManagedObjects(self) -> "a{oa{sa{sv}}}":
        p = MousePaths
        return {
            p.HID_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", HID_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}},
            p.HID_INFO_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", HID_INFORMATION_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.REPORT_MAP_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", REPORT_MAP_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.PROTOCOL_MODE_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", PROTOCOL_MODE_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read", "write-without-response"])}} ,
            p.INPUT_REPORT_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", REPORT_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["read", "notify"]), "Descriptors": Variant("ao", [p.REPORT_REF_DESC_PATH]), "Value": Variant("ay", self.input_report.value), "Notifying": Variant("b", self.input_report.notifying)}} ,
            p.REPORT_REF_DESC_PATH: {"org.bluez.GattDescriptor1": {"UUID": Variant("s", REPORT_REFERENCE_DESC_UUID), "Characteristic": Variant("o", p.INPUT_REPORT_PATH), "Flags": Variant("as", ["read"])}} ,
            p.CONTROL_POINT_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", HID_CONTROL_POINT_UUID), "Service": Variant("o", p.HID_SERVICE_PATH), "Flags": Variant("as", ["write-without-response"])}} ,
            p.BATTERY_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", BATTERY_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}} ,
            p.BATTERY_LEVEL_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", BATTERY_LEVEL_UUID), "Service": Variant("o", p.BATTERY_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.DEVICE_INFO_SERVICE_PATH: {"org.bluez.GattService1": {"UUID": Variant("s", DEVICE_INFO_SERVICE_UUID), "Primary": Variant("b", True), "Includes": Variant("ao", [])}} ,
            p.MANUFACTURER_NAME_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", MANUFACTURER_NAME_UUID), "Service": Variant("o", p.DEVICE_INFO_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
            p.PNP_ID_PATH: {"org.bluez.GattCharacteristic1": {"UUID": Variant("s", PNP_ID_UUID), "Service": Variant("o", p.DEVICE_INFO_SERVICE_PATH), "Flags": Variant("as", ["read"])}} ,
        }


keyboard_profile = SimpleNamespace(
    HID_SERVICE_UUID=HID_SERVICE_UUID,
    BATTERY_SERVICE_UUID=BATTERY_SERVICE_UUID,
    DEVICE_INFO_SERVICE_UUID=DEVICE_INFO_SERVICE_UUID,
    HID_INFORMATION_UUID=HID_INFORMATION_UUID,
    REPORT_MAP_UUID=REPORT_MAP_UUID,
    HID_CONTROL_POINT_UUID=HID_CONTROL_POINT_UUID,
    REPORT_UUID=REPORT_UUID,
    PROTOCOL_MODE_UUID=PROTOCOL_MODE_UUID,
    BATTERY_LEVEL_UUID=BATTERY_LEVEL_UUID,
    MANUFACTURER_NAME_UUID=MANUFACTURER_NAME_UUID,
    PNP_ID_UUID=PNP_ID_UUID,
    REPORT_REFERENCE_DESC_UUID=REPORT_REFERENCE_DESC_UUID,
    KEYBOARD_REPORT_MAP=KEYBOARD_REPORT_MAP,
    KeyboardPaths=KeyboardPaths,
    KeyboardState=KeyboardState,
    GattService=GattService,
    GattCharacteristic=GattCharacteristic,
    HIDInformationCharacteristic=KeyboardHIDInformationCharacteristic,
    ReportMapCharacteristic=KeyboardReportMapCharacteristic,
    ProtocolModeCharacteristic=KeyboardProtocolModeCharacteristic,
    InputReportCharacteristic=KeyboardInputReportCharacteristic,
    HIDControlPointCharacteristic=KeyboardHIDControlPointCharacteristic,
    ReportReferenceDescriptor=KeyboardReportReferenceDescriptor,
    BatteryLevelCharacteristic=KeyboardBatteryLevelCharacteristic,
    ManufacturerNameCharacteristic=KeyboardManufacturerNameCharacteristic,
    PnPIdCharacteristic=KeyboardPnPIdCharacteristic,
    KeyboardObjectManager=KeyboardObjectManager,
    _get_offset=_get_offset,
    _slice_bytes=_slice_bytes,
    _build_input_report=_build_input_report,
)


mouse_profile = SimpleNamespace(
    HID_SERVICE_UUID=HID_SERVICE_UUID,
    BATTERY_SERVICE_UUID=BATTERY_SERVICE_UUID,
    DEVICE_INFO_SERVICE_UUID=DEVICE_INFO_SERVICE_UUID,
    HID_INFORMATION_UUID=HID_INFORMATION_UUID,
    REPORT_MAP_UUID=REPORT_MAP_UUID,
    HID_CONTROL_POINT_UUID=HID_CONTROL_POINT_UUID,
    REPORT_UUID=REPORT_UUID,
    PROTOCOL_MODE_UUID=PROTOCOL_MODE_UUID,
    BATTERY_LEVEL_UUID=BATTERY_LEVEL_UUID,
    MANUFACTURER_NAME_UUID=MANUFACTURER_NAME_UUID,
    PNP_ID_UUID=PNP_ID_UUID,
    REPORT_REFERENCE_DESC_UUID=REPORT_REFERENCE_DESC_UUID,
    BUTTON_NONE=BUTTON_NONE,
    BUTTON_LEFT=BUTTON_LEFT,
    BUTTON_RIGHT=BUTTON_RIGHT,
    BUTTON_MIDDLE=BUTTON_MIDDLE,
    MOUSE_REPORT_MAP=MOUSE_REPORT_MAP,
    MousePaths=MousePaths,
    MouseState=MouseState,
    GattService=GattService,
    GattCharacteristic=GattCharacteristic,
    HIDInformationCharacteristic=MouseHIDInformationCharacteristic,
    ReportMapCharacteristic=MouseReportMapCharacteristic,
    ProtocolModeCharacteristic=MouseProtocolModeCharacteristic,
    InputReportCharacteristic=MouseInputReportCharacteristic,
    HIDControlPointCharacteristic=MouseHIDControlPointCharacteristic,
    ReportReferenceDescriptor=MouseReportReferenceDescriptor,
    BatteryLevelCharacteristic=MouseBatteryLevelCharacteristic,
    ManufacturerNameCharacteristic=MouseManufacturerNameCharacteristic,
    PnPIdCharacteristic=MousePnPIdCharacteristic,
    MouseObjectManager=MouseObjectManager,
    _get_offset=_get_offset,
    _slice_bytes=_slice_bytes,
    _build_mouse_report=_build_mouse_report,
    _encode_button=_encode_button,
)
