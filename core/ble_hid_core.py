import asyncio
from dbus_next import BusType, Variant
from dbus_next.aio import MessageBus
from dbus_next.constants import PropertyAccess
from dbus_next.errors import DBusError
from dbus_next.service import ServiceInterface, dbus_property, method

from .keycodes import MOD_NONE, encode_key
from .ble_hid_profile import keyboard_profile as kp
from .ble_hid_profile import mouse_profile as mp

"""定义蓝牙相关常量和核心类"""
BLUEZ           = "org.bluez"        # BlueZ服务的D-BUS名称
BLUEZ_ROOT_PATH = "/org/bluez"       # 蓝牙根路径
ADAPTER_PATH    = "/org/bluez/hci0"  # 蓝牙适配器BUS路径
BLUEZ_OBJ_MGR_PATH = "/"


async def _get_adapter_devices(bus):
    if bus is None:
        return []

    try:
        introspection = await bus.introspect(BLUEZ, BLUEZ_OBJ_MGR_PATH)
        root_obj = bus.get_proxy_object(BLUEZ, BLUEZ_OBJ_MGR_PATH, introspection)
        obj_mgr = root_obj.get_interface("org.freedesktop.DBus.ObjectManager")
        managed_objects = await obj_mgr.call_get_managed_objects()
    except Exception:
        return []

    devices = []
    for device_path, interfaces in managed_objects.items():
        dev1_props = interfaces.get("org.bluez.Device1")
        if dev1_props is None:
            continue

        adapter = dev1_props.get("Adapter")
        if adapter is not None and adapter.value != ADAPTER_PATH:
            continue

        devices.append((device_path, dev1_props))

    return devices


async def _set_device_trusted(bus, device_path):
    try:
        introspection = await bus.introspect(BLUEZ, device_path)
        device_obj = bus.get_proxy_object(BLUEZ, device_path, introspection)
        props = device_obj.get_interface("org.freedesktop.DBus.Properties")
        await props.call_set("org.bluez.Device1", "Trusted", Variant("b", True))
        return True
    except Exception:
        return False


async def _disconnect_device(bus, device_path):
    try:
        introspection = await bus.introspect(BLUEZ, device_path)
        device_obj = bus.get_proxy_object(BLUEZ, device_path, introspection)
        device = device_obj.get_interface("org.bluez.Device1")
        await device.call_disconnect()
        return True
    except Exception:
        return False


#ServiceInterface是dbus_next库中用于定义D-Bus服务接口的基类。通过继承ServiceInterface并使用@method和@dbus_property装饰器，可以定义D-Bus方法和属性，从而实现与其他D-Bus客户端的通信。
class PairingAgent(ServiceInterface):
    """BlueZ Agent1 implementation for on-device pairing UX."""

    def __init__(self, confirm_pairing=None):
        super().__init__("org.bluez.Agent1")#创建一个 D-Bus 服务接口，接口名为 "org.bluez.Agent1"
        self.confirm_pairing = confirm_pairing or (lambda _device, _passkey: True)#回调函数

    @method()
    def Release(self):
        print("Pairing agent released")

    @method()
    def RequestConfirmation(self, device: "o", passkey: "u"):
        print("Pairing confirmation requested:", device, "{:06d}".format(passkey))
        approved = bool(self.confirm_pairing(device, int(passkey)))
        if not approved:
            raise DBusError("org.bluez.Error.Rejected", "Passkey rejected")

    @method()
    def RequestAuthorization(self, device: "o"):
        approved = bool(self.confirm_pairing(device, None))
        if not approved:
            raise DBusError("org.bluez.Error.Rejected", "Authorization rejected")

    @method()
    def AuthorizeService(self, device: "o", uuid: "s"):
        print("Authorize service:", device, uuid)

    @method()
    def Cancel(self):
        print("Pairing request canceled")


class Advertisement(ServiceInterface):
    def __init__(self, local_name, service_uuids, appearance=961):
        super().__init__("org.bluez.LEAdvertisement1")
        self.local_name = local_name
        self.service_uuids = service_uuids
        self.appearance = appearance

    @method()
    def Release(self):
        print("Advertisement released")

    @dbus_property(access=PropertyAccess.READ)
    def Type(self) -> "s":
        return "peripheral"

    @dbus_property(access=PropertyAccess.READ)
    def LocalName(self) -> "s":
        return self.local_name

    @dbus_property(access=PropertyAccess.READ)
    def ServiceUUIDs(self) -> "as":
        return self.service_uuids

    @dbus_property(access=PropertyAccess.READ)
    def Appearance(self) -> "q":
        return self.appearance


class BleHidKbdCore:
    """Owns the BlueZ registration lifecycle for a keyboard app."""
    """BleHidCore类是一个核心类，负责管理蓝牙 HID 键盘应用的生命周期，包括蓝牙连接、服务注册、配对代理等功能。
      它提供了方法来启动和停止蓝牙服务，以及发送按键事件和文本输入。
      通过使用dbus_next库与BlueZ进行通信，实现了BLE HID键盘的功能。"""
    def __init__(self, device_name="M10-Keyboard", confirm_pairing=None):
        self.device_name = device_name                                          #设备名称
        self.bus = None                                                         #蓝牙对象
        self.adapter_obj = None                                                 #蓝牙适配器对象
        self.gatt_mgr = None                                                    #蓝牙服务管理对象
        self.adv_mgr = None                                                     #蓝牙广播管理对象
        self.agent_mgr = None                                                   #蓝牙配对代理管理对象
        self.state = kp.KeyboardState()                                         #键盘状态对象
        self.input_report = kp.InputReportCharacteristic(self.state)            #输入报告对象
        self.object_manager = kp.KeyboardObjectManager(self.input_report)       #对象管理对象
        self.pairing_agent = PairingAgent(confirm_pairing=confirm_pairing)      #配对代理对象
        self.advertisement = Advertisement(                                     #蓝牙广播对象     
            local_name=device_name,
            service_uuids=[
                kp.HID_SERVICE_UUID,
                "0000180f-0000-1000-8000-00805f9b34fb",
                "0000180a-0000-1000-8000-00805f9b34fb",
            ],
        )

    """连接到系统 D-Bus,并返回一个 MessageBus 实例，用于与 BlueZ 进行通信,类似于在应用程序和BlueZ之间插了一根数据线。"""
    async def _connect_bus(self):
        self.bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        return self.bus
    
    """配置HID适配器,并返回一个 HIDAdapter 实例。"""
    async def _configure_adapter(self):
        introspection = await self.bus.introspect(BLUEZ, ADAPTER_PATH)                          #获取适配器对象
        self.adapter_obj = self.bus.get_proxy_object(BLUEZ, ADAPTER_PATH, introspection)        #创建适配器代理对象
        props = self.adapter_obj.get_interface("org.freedesktop.DBus.Properties")               #获取属性接口 这个接口用于设置/获取DBus对象的属性
        await props.call_set("org.bluez.Adapter1", "Powered", Variant("b", True))               #开启电源
        await props.call_set("org.bluez.Adapter1", "Pairable", Variant("b", True))              #设置可配对
        await props.call_set("org.bluez.Adapter1", "Discoverable", Variant("b", True))          #设置可被发现
        await props.call_set("org.bluez.Adapter1", "Alias", Variant("s", self.device_name))     #设置适配器别名
        self.gatt_mgr = self.adapter_obj.get_interface("org.bluez.GattManager1")                #获取GATT管理接口
        self.adv_mgr  = self.adapter_obj.get_interface("org.bluez.LEAdvertisingManager1")       #获取LE广播管理接口

        root_introspection = await self.bus.introspect(BLUEZ, BLUEZ_ROOT_PATH)                  #获取根对象
        root_obj = self.bus.get_proxy_object(BLUEZ, BLUEZ_ROOT_PATH, root_introspection)        #创建根代理对象
        self.agent_mgr = root_obj.get_interface("org.bluez.AgentManager1")                      #获取配对代理管理接口   

    async def _prepare_reconnect_state(self):
        if self.adapter_obj is None:
            return

        props = self.adapter_obj.get_interface("org.freedesktop.DBus.Properties")
        try:
            await props.call_set("org.bluez.Adapter1", "PairableTimeout", Variant("u", 0))
        except Exception:
            pass
        try:
            await props.call_set("org.bluez.Adapter1", "DiscoverableTimeout", Variant("u", 0))
        except Exception:
            pass

        await self._trust_paired_hosts()

    async def _trust_paired_hosts(self):
        for device_path, dev1_props in await _get_adapter_devices(self.bus):
            paired = dev1_props.get("Paired")
            if paired is None or not bool(paired.value):
                continue

            trusted = dev1_props.get("Trusted")
            if trusted is not None and bool(trusted.value):
                continue

            await _set_device_trusted(self.bus, device_path)

    async def _disconnect_connected_host(self):
        for device_path, dev1_props in await _get_adapter_devices(self.bus):
            connected = dev1_props.get("Connected")
            if connected is None or not bool(connected.value):
                continue

            if await _disconnect_device(self.bus, device_path):
                await asyncio.sleep(0.15)
                return

    """"这个方法将所有蓝牙键盘的组件(服务、特性、广告、代理,一个个类)发布到DBus总线上,使蓝牙协议栈(BlueZ)可以发现和使用这些对象"""
    def _export_objects(self):
        self.bus.export(kp.KeyboardPaths.APP_PATH, self.object_manager)
        self.bus.export(
            kp.KeyboardPaths.HID_SERVICE_PATH,
            kp.GattService(kp.HID_SERVICE_UUID, kp.KeyboardPaths.HID_SERVICE_PATH),
        )
        self.bus.export(kp.KeyboardPaths.HID_INFO_PATH, kp.HIDInformationCharacteristic())
        self.bus.export(kp.KeyboardPaths.REPORT_MAP_PATH, kp.ReportMapCharacteristic())
        self.bus.export(
            kp.KeyboardPaths.PROTOCOL_MODE_PATH,
            kp.ProtocolModeCharacteristic(self.state),
        )
        self.bus.export(kp.KeyboardPaths.INPUT_REPORT_PATH, self.input_report)
        self.bus.export(kp.KeyboardPaths.CONTROL_POINT_PATH, kp.HIDControlPointCharacteristic())
        self.bus.export(kp.KeyboardPaths.REPORT_REF_DESC_PATH, kp.ReportReferenceDescriptor())

        self.bus.export(
            kp.KeyboardPaths.BATTERY_SERVICE_PATH,
            kp.GattService(
                "0000180f-0000-1000-8000-00805f9b34fb",
                kp.KeyboardPaths.BATTERY_SERVICE_PATH,
            ),
        )
        self.bus.export(kp.KeyboardPaths.BATTERY_LEVEL_PATH, kp.BatteryLevelCharacteristic())

        self.bus.export(
            kp.KeyboardPaths.DEVICE_INFO_SERVICE_PATH,
            kp.GattService(
                "0000180a-0000-1000-8000-00805f9b34fb",
                kp.KeyboardPaths.DEVICE_INFO_SERVICE_PATH,
            ),
        )
        self.bus.export(
            kp.KeyboardPaths.MANUFACTURER_NAME_PATH,
            kp.ManufacturerNameCharacteristic(),
        )
        self.bus.export(kp.KeyboardPaths.PNP_ID_PATH, kp.PnPIdCharacteristic())
        self.bus.export(kp.KeyboardPaths.ADV_PATH, self.advertisement)
        self.bus.export(kp.KeyboardPaths.AGENT_PATH, self.pairing_agent)

    async def start(self):
        try:
            await self._connect_bus()            #连接系统D-Bus
            await self._configure_adapter()      #配置适配器
            await self._prepare_reconnect_state()
            self._export_objects()               #发布对象到DBus总线
        except Exception as e:
            # 捕获D-Bus连接或适配器配置失败的底层异常，向上抛出带明确语义的异常
            raise RuntimeError(
                f"Bluetooth adapter initialization failed for '{self.device_name}'. "
                f"Please check if Bluetooth is turned on. Error: {e}"
            ) from e

        if self.agent_mgr is not None:
            await self.agent_mgr.call_register_agent(kp.KeyboardPaths.AGENT_PATH, "DisplayYesNo")  #注册配দায়代理
            try:
                await self.agent_mgr.call_request_default_agent(kp.KeyboardPaths.AGENT_PATH)       #设为默认
            except Exception:
                # Some systems require extra privileges; registration alone still helps.
                pass

        try:
            await self.gatt_mgr.call_register_application(kp.KeyboardPaths.APP_PATH, {})               #注册GATT应用
            await self.adv_mgr.call_register_advertisement(kp.KeyboardPaths.ADV_PATH, {})              #开始广播
        except Exception as e:
            raise RuntimeError(
                f"Failed to register Bluetooth services or start advertising for '{self.device_name}'. Error: {e}"
            ) from e

    async def stop(self):
        try:
            await self._disconnect_connected_host()
        except Exception:
            pass

        if self.adv_mgr is not None:
            try:
                await self.adv_mgr.call_unregister_advertisement(kp.KeyboardPaths.ADV_PATH)
            except Exception:
                pass
        if self.gatt_mgr is not None:
            try:
                await self.gatt_mgr.call_unregister_application(kp.KeyboardPaths.APP_PATH, {})
            except Exception:
                pass
        if self.agent_mgr is not None:
            try:
                await self.agent_mgr.call_unregister_agent(kp.KeyboardPaths.AGENT_PATH)
            except Exception:
                pass
        if self.bus is not None:
            try:
                self.bus.disconnect()
            except Exception:
                pass

        self.bus = None
        self.adapter_obj = None
        self.gatt_mgr = None
        self.adv_mgr = None
        self.agent_mgr = None

    async def wait_connected(self, poll_s=0.2, timeout_s=None):
        """
        等待主机连接。
        :param poll_s: 轮询间隔(秒)
        :param timeout_s: 超时时间(秒)，默认None为一直等待。若超时未连接将抛出TimeoutError。
        """
        waited = 0.0
        while not self.state.connected:
            if timeout_s is not None and waited >= timeout_s:
                raise TimeoutError(
                    f"Wait for Bluetooth connection timed out ({timeout_s} seconds) for '{self.device_name}'."
                )
            await asyncio.sleep(poll_s)
            waited += poll_s

    async def press(self, key, hold_s=0.08, modifier=MOD_NONE):
        try:
            base_modifier, keycode = encode_key(key)
        except Exception as e:
            raise ValueError(f"Failed to encode key '{key}', it might be unsupported. Error: {e}")
            
        try:
            await self.input_report.send_keypress(
                modifier | base_modifier,
                keycode,
                hold_s=hold_s,
            )
        except Exception as e:
            raise ConnectionError(
                f"Failed to send keyboard keypress report. Device might be disconnected. Error: {e}"
            ) from e

    async def long_press(self, key, modifier=MOD_NONE):
        try:
            base_modifier, keycode = encode_key(key)
        except Exception as e:
            raise ValueError(f"Failed to encode key '{key}', it might be unsupported. Error: {e}") from e

        try:
            await self.input_report.key_down(modifier | base_modifier, keycode)
        except Exception as e:
            raise ConnectionError(
                f"Failed to send keyboard long-press report. Device might be disconnected. Error: {e}"
            ) from e

    async def release(self):
        try:
            await self.input_report.key_up()
        except Exception as e:
            raise ConnectionError(
                f"Failed to send keyboard key-up report. Device might be disconnected. Error: {e}"
            ) from e



class BleHidMouseCore:
    """Owns the BlueZ registration lifecycle for a mouse app."""

    def __init__(self, device_name="M10-Mouse", confirm_pairing=None):
        self.device_name = device_name
        self.bus = None
        self.adapter_obj = None
        self.gatt_mgr = None
        self.adv_mgr = None
        self.agent_mgr = None
        self.state = mp.MouseState()
        self.input_report = mp.InputReportCharacteristic(self.state)
        self.object_manager = mp.MouseObjectManager(self.input_report)
        self.pairing_agent = PairingAgent(confirm_pairing=confirm_pairing)
        self.advertisement = Advertisement(
            local_name=device_name,
            service_uuids=[mp.HID_SERVICE_UUID, mp.BATTERY_SERVICE_UUID, mp.DEVICE_INFO_SERVICE_UUID],
            appearance=962,
        )

    async def _connect_bus(self):
        self.bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
        return self.bus

    async def _configure_adapter(self):
        introspection = await self.bus.introspect(BLUEZ, ADAPTER_PATH)
        self.adapter_obj = self.bus.get_proxy_object(BLUEZ, ADAPTER_PATH, introspection)
        props = self.adapter_obj.get_interface("org.freedesktop.DBus.Properties")
        await props.call_set("org.bluez.Adapter1", "Powered", Variant("b", True))
        await props.call_set("org.bluez.Adapter1", "Pairable", Variant("b", True))
        await props.call_set("org.bluez.Adapter1", "Discoverable", Variant("b", True))
        await props.call_set("org.bluez.Adapter1", "Alias", Variant("s", self.device_name))
        self.gatt_mgr = self.adapter_obj.get_interface("org.bluez.GattManager1")
        self.adv_mgr = self.adapter_obj.get_interface("org.bluez.LEAdvertisingManager1")

        root_introspection = await self.bus.introspect(BLUEZ, BLUEZ_ROOT_PATH)
        root_obj = self.bus.get_proxy_object(BLUEZ, BLUEZ_ROOT_PATH, root_introspection)
        self.agent_mgr = root_obj.get_interface("org.bluez.AgentManager1")

    async def _prepare_reconnect_state(self):
        if self.adapter_obj is None:
            return

        props = self.adapter_obj.get_interface("org.freedesktop.DBus.Properties")
        try:
            await props.call_set("org.bluez.Adapter1", "PairableTimeout", Variant("u", 0))
        except Exception:
            pass
        try:
            await props.call_set("org.bluez.Adapter1", "DiscoverableTimeout", Variant("u", 0))
        except Exception:
            pass

        await self._trust_paired_hosts()

    async def _trust_paired_hosts(self):
        for device_path, dev1_props in await _get_adapter_devices(self.bus):
            paired = dev1_props.get("Paired")
            if paired is None or not bool(paired.value):
                continue

            trusted = dev1_props.get("Trusted")
            if trusted is not None and bool(trusted.value):
                continue

            await _set_device_trusted(self.bus, device_path)

    async def _disconnect_connected_host(self):
        for device_path, dev1_props in await _get_adapter_devices(self.bus):
            connected = dev1_props.get("Connected")
            if connected is None or not bool(connected.value):
                continue

            if await _disconnect_device(self.bus, device_path):
                await asyncio.sleep(0.15)
                return

    def _export_objects(self):
        self.bus.export(mp.MousePaths.APP_PATH, self.object_manager)
        self.bus.export(mp.MousePaths.HID_SERVICE_PATH, kp.GattService(mp.HID_SERVICE_UUID, mp.MousePaths.HID_SERVICE_PATH))
        self.bus.export(mp.MousePaths.HID_INFO_PATH, mp.HIDInformationCharacteristic())
        self.bus.export(mp.MousePaths.REPORT_MAP_PATH, mp.ReportMapCharacteristic())
        self.bus.export(mp.MousePaths.PROTOCOL_MODE_PATH, mp.ProtocolModeCharacteristic(self.state))
        self.bus.export(mp.MousePaths.INPUT_REPORT_PATH, self.input_report)
        self.bus.export(mp.MousePaths.CONTROL_POINT_PATH, mp.HIDControlPointCharacteristic())
        self.bus.export(mp.MousePaths.REPORT_REF_DESC_PATH, mp.ReportReferenceDescriptor())

        self.bus.export(mp.MousePaths.BATTERY_SERVICE_PATH, kp.GattService(mp.BATTERY_SERVICE_UUID, mp.MousePaths.BATTERY_SERVICE_PATH))
        self.bus.export(mp.MousePaths.BATTERY_LEVEL_PATH, mp.BatteryLevelCharacteristic())

        self.bus.export(mp.MousePaths.DEVICE_INFO_SERVICE_PATH, kp.GattService(mp.DEVICE_INFO_SERVICE_UUID, mp.MousePaths.DEVICE_INFO_SERVICE_PATH))
        self.bus.export(mp.MousePaths.MANUFACTURER_NAME_PATH, mp.ManufacturerNameCharacteristic())
        self.bus.export(mp.MousePaths.PNP_ID_PATH, mp.PnPIdCharacteristic())

        self.bus.export(mp.MousePaths.ADV_PATH, self.advertisement)
        self.bus.export(mp.MousePaths.AGENT_PATH, self.pairing_agent)

    async def start(self):
        try:
            await self._connect_bus()
            await self._configure_adapter()
            await self._prepare_reconnect_state()
            self._export_objects()
        except Exception as e:
            raise RuntimeError(
                f"Bluetooth adapter initialization failed for '{self.device_name}'. "
                f"Please check if Bluetooth is turned on. Error: {e}"
            ) from e

        if self.agent_mgr is not None:
            await self.agent_mgr.call_register_agent(mp.MousePaths.AGENT_PATH, "DisplayYesNo")
            try:
                await self.agent_mgr.call_request_default_agent(mp.MousePaths.AGENT_PATH)
            except Exception:
                pass

        try:
            await self.gatt_mgr.call_register_application(mp.MousePaths.APP_PATH, {})
            await self.adv_mgr.call_register_advertisement(mp.MousePaths.ADV_PATH, {})
        except Exception as e:
            raise RuntimeError(
                f"Failed to register Bluetooth services or start advertising for '{self.device_name}'. Error: {e}"
            ) from e

    async def stop(self):
        try:
            await self._disconnect_connected_host()
        except Exception:
            pass

        if self.adv_mgr is not None:
            try:
                await self.adv_mgr.call_unregister_advertisement(mp.MousePaths.ADV_PATH)
            except Exception:
                pass
        if self.gatt_mgr is not None:
            try:
                await self.gatt_mgr.call_unregister_application(mp.MousePaths.APP_PATH, {})
            except Exception:
                pass
        if self.agent_mgr is not None:
            try:
                await self.agent_mgr.call_unregister_agent(mp.MousePaths.AGENT_PATH)
            except Exception:
                pass
        if self.bus is not None:
            try:
                self.bus.disconnect()
            except Exception:
                pass

        self.bus = None
        self.adapter_obj = None
        self.gatt_mgr = None
        self.adv_mgr = None
        self.agent_mgr = None

    async def wait_connected(self, poll_s=0.2, timeout_s=None):
        waited = 0.0
        while not self.state.connected:
            if timeout_s is not None and waited >= timeout_s:
                raise TimeoutError(
                    f"Wait for Bluetooth connection timed out ({timeout_s} seconds) for '{self.device_name}'."
                )
            await asyncio.sleep(poll_s)
            waited += poll_s

    async def move(self, dx=0, dy=0):
        try:
            await self.input_report.move(dx=dx, dy=dy)
        except Exception as e:
            raise ConnectionError(
                f"Failed to send mouse move report. Device might be disconnected. Error: {e}"
            ) from e

    async def scroll(self, delta):
        try:
            await self.input_report.scroll(delta)
        except Exception as e:
            raise ConnectionError(
                f"Failed to send mouse scroll report. Device might be disconnected. Error: {e}"
            ) from e

    async def press(self, button="left"):
        try:
            await self.input_report.press(button)
        except KeyError as e:
            raise ValueError(str(e)) from e
        except Exception as e:
            raise ConnectionError(
                f"Failed to send mouse button press report. Device might be disconnected. Error: {e}"
            ) from e

    async def release(self, button=None):
        try:
            await self.input_report.release(button)
        except KeyError as e:
            raise ValueError(str(e)) from e
        except Exception as e:
            raise ConnectionError(
                f"Failed to send mouse button release report. Device might be disconnected. Error: {e}"
            ) from e

    async def click(self, button="left", hold_s=0.08):
        try:
            await self.input_report.click(button, hold_s=hold_s)
        except KeyError as e:
            raise ValueError(str(e)) from e
        except Exception as e:
            raise ConnectionError(
                f"Failed to send mouse click report. Device might be disconnected. Error: {e}"
            ) from e
