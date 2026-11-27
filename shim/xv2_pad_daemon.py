"""
XV2 virtual gamepad daemon.
Keeps a ViGEm X360 pad connected and applies commands from a file.

Command file: %TEMP%\\xv2_pad\\cmd.txt  (append lines; daemon applies and acks)
Line formats:
  A / B / X / Y / START / BACK / LS / RS / GUIDE / DPADU / DPADD / DPADL / DPADR
  LTHR <0-255>   RTHR <0-255>
  LX <x> LY <y> RX <x> RY <y>   (stick values -32768..32767; separate lines ok)
  RESET
  HOLD <ms>      (keep current report for N ms before applying next line)

Ack file: %TEMP%\\xv2_pad\\ack.txt  (daemon writes "<line> ok|<err>" after each)
"""
import os, sys, time

sys.path.insert(0, r"C:\Users\DAngelo\AppData\Local\Temp\xv2-geo-gamepad-client")
from vgamepad import VX360Gamepad
from vgamepad.win.vigem_commons import XUSB_BUTTON

CMD_DIR = os.path.join(os.environ["TEMP"], "xv2_pad")
os.makedirs(CMD_DIR, exist_ok=True)
CMD_FILE = os.path.join(CMD_DIR, "cmd.txt")
ACK_FILE = os.path.join(CMD_DIR, "ack.txt")

BUTTONS = {
    "A": XUSB_BUTTON.XUSB_GAMEPAD_A,
    "B": XUSB_BUTTON.XUSB_GAMEPAD_B,
    "X": XUSB_BUTTON.XUSB_GAMEPAD_X,
    "Y": XUSB_BUTTON.XUSB_GAMEPAD_Y,
    "START": XUSB_BUTTON.XUSB_GAMEPAD_START,
    "BACK": XUSB_BUTTON.XUSB_GAMEPAD_BACK,
    "LS": XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER,
    "RS": XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "GUIDE": XUSB_BUTTON.XUSB_GAMEPAD_GUIDE,
    "DPADU": XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,
    "DPADD": XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    "DPADL": XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
    "DPADR": XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
}

def open_ack():
    with open(ACK_FILE, "w", encoding="utf-8"):
        pass

def ack(line, msg="ok"):
    with open(ACK_FILE, "a", encoding="utf-8") as f:
        f.write(f"{line} {msg}\n")

open_ack()
pad = VX360Gamepad()
pad.update()
print("pad connected: vid=%04x pid=%04x index=%d" % (pad.get_vid(), pad.get_pid(), pad.get_index()), flush=True)

seen = set()
last_tick = time.time()
hold_ms = 0

def apply_line(line, pad):
    parts = line.split()
    if not parts:
        return
    head = parts[0]
    if head.startswith("TAP"):
        btn = parts[1] if len(parts) > 1 else "A"
        ms = int(parts[2]) if len(parts) > 2 else 120
        if btn in BUTTONS:
            pad.press_button(BUTTONS[btn])
            pad.update()
            time.sleep(ms / 1000.0)
            pad.release_button(BUTTONS[btn])
            pad.update()
        else:
            raise ValueError("unknown button: %r" % btn)
        return
    if head in BUTTONS:
        pad.press_button(BUTTONS[head])
    elif head == "RESET":
        pad.reset()
    elif head == "LTHR" and len(parts) > 1:
        pad.left_trigger(int(parts[1]))
    elif head == "RTHR" and len(parts) > 1:
        pad.right_trigger(int(parts[1]))
    elif head == "LX" and len(parts) > 1:
        pad.left_joystick(int(parts[1]), pad.report.sThumbLY)
    elif head == "LY" and len(parts) > 1:
        pad.left_joystick(pad.report.sThumbLX, int(parts[1]))
    elif head == "RX" and len(parts) > 1:
        pad.right_joystick(int(parts[1]), pad.report.sThumbRY)
    elif head == "RY" and len(parts) > 1:
        pad.right_joystick(pad.report.sThumbRX, int(parts[1]))
    elif head == "CLEAN":
        seen.clear()
        return
    else:
        raise ValueError("unknown command: %r" % line)
    pad.update()

while True:
    if os.path.exists(CMD_FILE):
        with open(CMD_FILE, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        for line in lines:
            if line in seen:
                continue
            seen.add(line)
            if line.startswith("HOLD"):
                ms = int(line.split()[1])
                ack(line, "ok")
                time.sleep(ms / 1000.0)
                continue
            try:
                apply_line(line, pad)
                ack(line, "ok")
            except Exception as e:
                ack(line, "err:%s" % e)
    # periodic refresh so XInput keeps seeing the pad
    if time.time() - last_tick > 0.5:
        pad.update()
        last_tick = time.time()
    time.sleep(0.05)
