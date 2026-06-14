"""
Govee H6076 LAN Control
Protocol: DreamView over UDP
Device: 192.168.68.75 | Send: 4003 | Recv: 4002
LEDs: 14 segments
"""

import socket
import json
import base64
import colorsys
import time

GOVEE_IP = "192.168.68.75"
GOVEE_PORT = 4003
RECV_PORT = 4002
LED_COUNT = 84


def _send(msg: dict):
    data = json.dumps(msg).encode()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(data, (GOVEE_IP, GOVEE_PORT))


def _xor(data: list) -> int:
    r = 0
    for b in data:
        r ^= b
    return r


def _dreamview(colors: list[tuple]):
    """Send per-LED colors via DreamView protocol. colors = [(r,g,b), ...]"""
    flat = [v for rgb in colors for v in rgb]
    # DreamView "segment" header (byte[2]=0xFA, byte[4]=0x00) — proven on H6076 @ 84 LEDs.
    # The old [..0x20..0x01..] header is "stretch" mode and breaks above ~14 LEDs.
    header = [0xBB, 0x00, 0xFA, 0xB0, 0x00, len(colors)]
    packet = header + flat
    packet.append(_xor(packet))
    encoded = base64.b64encode(bytes(packet)).decode()
    _send({"msg": {"cmd": "razer", "data": {"pt": encoded}}})


def _razer_mode(enable: bool):
    pt = "uwABsQEK" if enable else "uwABsQAL"
    _send({"msg": {"cmd": "razer", "data": {"pt": pt}}})


# ── Public API ────────────────────────────────────────────────────────────────

def turn_on():
    _send({"msg": {"cmd": "turn", "data": {"value": 1}}})


def turn_off():
    _razer_mode(False)
    _send({"msg": {"cmd": "turn", "data": {"value": 0}}})


def brightness(value: int):
    """0-100"""
    _send({"msg": {"cmd": "brightness", "data": {"value": max(0, min(100, value))}}})


def color_rgb(r: int, g: int, b: int):
    """Set all LEDs to one color."""
    _razer_mode(False)
    _send({"msg": {"cmd": "colorwc", "data": {"color": {"r": r, "g": g, "b": b}, "colorTemInKelvin": 0}}})


def color_temp(kelvin: int):
    """2000-9000K"""
    _razer_mode(False)
    _send({"msg": {"cmd": "colorwc", "data": {"color": {"r": 0, "g": 0, "b": 0}, "colorTemInKelvin": kelvin}}})


def set_leds(colors: list[tuple]):
    """Set each LED individually. colors = [(r,g,b), ...] length must equal LED_COUNT."""
    if len(colors) != LED_COUNT:
        raise ValueError(f"Expected {LED_COUNT} colors, got {len(colors)}")
    _dreamview(colors)


def rainbow(offset: float = 0.0):
    """Full rainbow across all LEDs. offset 0.0-1.0 shifts hue."""
    colors = []
    for i in range(LED_COUNT):
        h = (i / LED_COUNT + offset) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 1.0, 1.0)
        colors.append((int(r * 255), int(g * 255), int(b * 255)))
    _dreamview(colors)


def rainbow_cycle(duration: float = 5.0, fps: int = 30):
    """Animate rainbow cycling for `duration` seconds."""
    delay = 1.0 / fps
    steps = int(duration * fps)
    turn_on()
    time.sleep(0.1)
    _razer_mode(True)
    time.sleep(0.1)
    for i in range(steps):
        rainbow(offset=i / steps)
        time.sleep(delay)


def status() -> dict | None:
    msg = json.dumps({"msg": {"cmd": "devStatus", "data": {}}}).encode()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(3)
    s.bind(("", RECV_PORT))
    s.sendto(msg, (GOVEE_IP, GOVEE_PORT))
    try:
        data, _ = s.recvfrom(1024)
        return json.loads(data)["msg"]["data"]
    except socket.timeout:
        return None
    finally:
        s.close()


# ── Scene shortcuts ───────────────────────────────────────────────────────────

def _scene(code: int):
    packet = bytearray(20)
    packet[0] = 0x33
    packet[1] = 0x05
    packet[2] = 0x04
    packet[3] = code & 0xFF
    packet[4] = (code >> 8) & 0xFF
    checksum = 0
    for b in packet[:19]:
        checksum ^= b
    packet[19] = checksum
    encoded = base64.b64encode(bytes(packet)).decode()
    _send({"msg": {"cmd": "ptReal", "data": {"command": [encoded]}}})


SCENES = {
    "fire": 2151,
    "sunrise": 2152,
    "sunset": 2153,
    "wave": 2154,
    "ripple": 35,
    "meteor": 50,
    "fireworks": 41,
    "heartbeat": 2160,
    "party": 2478,
    "christmas": 2474,
}


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"

    if cmd == "on":
        turn_on()
    elif cmd == "off":
        turn_off()
    elif cmd == "status":
        print(status())
    elif cmd == "rainbow":
        turn_on()
        time.sleep(0.1)
        _razer_mode(True)
        time.sleep(0.1)
        rainbow()
        print("Rainbow set!")
    elif cmd == "cycle":
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
        rainbow_cycle(duration=secs)
    elif cmd == "color" and len(sys.argv) == 5:
        color_rgb(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "temp" and len(sys.argv) == 3:
        color_temp(int(sys.argv[2]))
    elif cmd == "bright" and len(sys.argv) == 3:
        brightness(int(sys.argv[2]))
    elif cmd == "scene" and len(sys.argv) == 3:
        arg = sys.argv[2]
        _scene(SCENES[arg] if arg in SCENES else int(arg))
    elif cmd == "scenes":
        for name, code in SCENES.items():
            print(f"  {name}: {code}")
    else:
        print("Usage:")
        print("  python govee_h6076.py on|off|status|rainbow|scenes")
        print("  python govee_h6076.py cycle [seconds]")
        print("  python govee_h6076.py color <r> <g> <b>")
        print("  python govee_h6076.py temp <kelvin>")
        print("  python govee_h6076.py bright <0-100>")
        print("  python govee_h6076.py scene <name|code>")
