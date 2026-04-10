# M10_BLE_HID
本库专为M10硬件平台设计，提供BLE HID（人机接口设备）功能，
可将M10模拟成两个独立的BLE HID设备（键盘和鼠标），
主要用于青少儿编程与创意教育场景，便于教学和互动实验。

- [English Version](./README.md)

## 目录

* [简介](#简介)
* [安装](#安装)
* [方法](#方法)
* [兼容性](#兼容性)
* [历史](#历史)
* [致谢](#致谢)


## 简介
本库为M10平台提供简单易用的BLE HID键盘和鼠标模拟能力。

## 安装
将本库安装到M10后，首先连接WIFI，并运行如下命令：

由于v0.4.1镜像的BlueZ是5.50版本(v0.5.0镜像不需要升级)，这个版本太老了，所以需要升级BlueZ版本到5.66，升级方法如下：

一.安装依赖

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

二.下载并解压 BlueZ 5.66

```bash
cd /usr/local/src
wget https://www.kernel.org/pub/linux/bluetooth/bluez-5.66.tar.xz
tar xf bluez-5.66.tar.xz
cd bluez-5.66
```

三.配置并编译安装(预计耗时8分钟左右)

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

四.修改 bluetoothd 启动路径

```bash
mkdir -p /etc/systemd/system/bluetooth.service.d
cat >/etc/systemd/system/bluetooth.service.d/override.conf <<'EOF'
[Service]
ExecStart=
ExecStart=/usr/libexec/bluetooth/bluetoothd --experimental
EOF
```

五.重启

```bash
systemctl daemon-reload
systemctl restart bluetooth
```

六.检验是否安装成功

```bash
ps -o pid,args -C bluetoothd
readlink -f /proc/$(pidof bluetoothd)/exe
/usr/libexec/bluetooth/bluetoothd -v
```

如果看到类似结果：

```text
/usr/libexec/bluetooth/bluetoothd --experimental
/usr/libexec/bluetooth/bluetoothd
5.66
```

说明安装成功

防止枚举的蓝牙音频设备干扰 BLE HID 功能，建议先禁用音频服务：

1. 先立即停止（当前会话生效）

```bash
systemctl --user stop pulseaudio.service
systemctl --user stop pulseaudio.socket
```

2. 禁止开机自启

```bash
systemctl --user disable pulseaudio.service
systemctl --user disable pulseaudio.socket
```

3. 防止被其他组件再次拉起

```bash
systemctl --user mask pulseaudio.service
systemctl --user mask pulseaudio.socket
```

```python
python3 -m pip install dbus-next
python3 -u M10_BLE_HID/examples/01_demo_cli.py
python3 -u M10_BLE_HID/examples/02_simple_mouse_demo.py
```

如需在M10上实现可视化交互（如真实键盘鼠标操作）：
```python
python3 -u M10_BLE_HID/examples/03_demo_mouse_ui.py
python3 -u M10_BLE_HID/examples/04_demo_keyboard_ui.py
```

## 方法
### 键盘API

```python
class Keyboard:

    def __init__(self, name="M10-Keyboard", confirm_pairing=None):
        """
        初始化高层BLE键盘对象。
        @param name 设备蓝牙名称，默认值为 "M10-Keyboard"。
        @param confirm_pairing 配对确认回调函数。如果为 None（默认），则配对请求会自动接受，无需用户确认。

        confirm_pairing 参数允许你传入自定义回调函数来处理蓝牙配对确认。如果你希望设备在接受配对请求前需要用户操作（如按下按钮或显示验证码），可以在此传入你的函数。如果为 None，设备将采用默认行为，自动接受所有配对请求（即“Just Works”模式）。
        """
        
    async def start(self):
        """启动BLE服务。
        @details 使键盘可被主机发现和连接。
        @return 无
        """

    async def stop(self):
        """停止BLE服务。
        @details 停止BLE广播/服务并断开主机。
        @return 无
        """

    async def connect(self, timeout_s=None):
        """等待蓝牙连接。
        @details 阻塞直到主机设备连接。
        @param timeout_s 超时时间（秒），None为永久等待
        @return self
        @retval TimeoutError 超时抛出异常
        """

    async def press(self, key, hold_s=0.08, modifier=0):
        """按下并短暂释放一个按键。
        @details 发送一次按键操作（按下-短暂保持-松开）。
        @param key 按键（字符、特殊键名或(keycode, modifier)元组）
        @param hold_s 按下保持时间（秒，默认0.08）
        @param modifier 额外修饰键位掩码（默认0）
        修饰键来源：core/keycodes.py
        @n - MOD_NONE:        0x00
        @n - MOD_LEFT_CTRL:   0x01
        @n - MOD_LEFT_SHIFT:  0x02
        @n - MOD_LEFT_ALT:    0x04
        @n - MOD_LEFT_META:   0x08
        @n - MOD_RIGHT_CTRL:  0x10
        @n - MOD_RIGHT_SHIFT: 0x20
        @n - MOD_RIGHT_ALT:   0x40
        @n - MOD_RIGHT_META:  0x80
        @return 无
        """

    async def long_press(self, key, modifier=0):
        """长按一个按键。
        @details 只发送按下，不自动松开。适合长按/组合键，需手动release。
        @param key 按键
        @param modifier 修饰键位掩码
        修饰键来源：core/keycodes.py
        @n - MOD_NONE:        0x00
        @n - MOD_LEFT_CTRL:   0x01
        @n - MOD_LEFT_SHIFT:  0x02
        @n - MOD_LEFT_ALT:    0x04
        @n - MOD_LEFT_META:   0x08
        @n - MOD_RIGHT_CTRL:  0x10
        @n - MOD_RIGHT_SHIFT: 0x20
        @n - MOD_RIGHT_ALT:   0x40
        @n - MOD_RIGHT_META:  0x80
        @return 无
        """

    async def release(self):
        """松开所有按键。
        @details 发送松开信号，释放当前所有按下的键。
        @return 无
        """
```

### 鼠标API

```python
class Mouse:
    def __init__(self, name="M10-Mouse", confirm_pairing=None):
        """
        初始化高层BLE鼠标对象。
        @param name 设备蓝牙名称，默认值为 "M10-Mouse"。
        @param confirm_pairing 配对确认回调函数。如果为 None（默认），则配对请求会自动接受，无需用户确认。

        confirm_pairing 参数允许你传入自定义回调函数来处理蓝牙配对确认。如果你希望设备在接受配对请求前需要用户操作（如按下按钮或显示验证码），可以在此传入你的函数。如果为 None，设备将采用默认行为，自动接受所有配对请求（即“Just Works”模式）。
        """

    async def start(self):
        """启动BLE服务。
        @details 使鼠标可被主机发现和连接。
        @return 无
        """

    async def stop(self):
        """停止BLE服务。
        @details 停止BLE广播/服务并断开主机。
        @return 无
        """

    async def connect(self):
        """等待主机连接。
        @details 阻塞直到主机连接。
        @return self
        """

    async def move(self, dx=0, dy=0):
        """鼠标移动。
        @details 发送相对移动量到主机。
        @param dx 水平移动[-127,127]，正右负左
        @param dy 垂直移动[-127,127]，正下负上
        @return 无
        """

    async def scroll(self, delta):
        """鼠标滚轮。
        @details 发送滚轮滚动量到主机。
        @param delta 滚轮增量[-127,127]
        @return 无
        """

    async def press(self, button="left"):
        """按下鼠标按键（不自动松开）。
        @details 支持left/middle/right
        @param button 按键名
        @return 无
        """

    async def release(self, button=None):
        """松开鼠标按键。
        @details 松开指定或全部鼠标按键
        @param button 按键名或None
        @return 无
        """

    async def click(self, button="left", hold_s=0.08):
        """单击鼠标按键。
        @details 按下并自动松开
        @param button 按键名
        @param hold_s 按下保持时间（秒，默认0.08）
        @return 无
        """
```

## 兼容性
| Platform | Work Well | Work Wrong | Untested | Remarks |
|----------|-----------|------------|----------|---------|
|M10 | √ || | |

## 历史
- 2026/03/31 - 1.0.0 版本

## 创作者
Written by PLELES (feng.yang@dfrobot.com),2026.(Welcome to our [website](https://www.dfrobot.com/))