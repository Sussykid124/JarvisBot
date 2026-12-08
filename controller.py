"""Drive JarvisBot with an SDL-mapped gamepad over Bluetooth or USB."""
import argparse
import os
import signal
import time

PERIOD = 0.05
MAX_LOOP_GAP = 0.25
DEADZONE = 0.30


class DriveGate:
    """Require a neutral stick and released enable button before motion."""

    def __init__(self):
        self.ready = False

    def reset(self):
        self.ready = False

    def command(self, x, y, enabled, stop=False):
        neutral = max(abs(x), abs(y)) < DEADZONE
        if stop:
            self.reset()
            return b"s"
        if not enabled:
            self.ready = neutral
            return b"s"
        if not self.ready or neutral:
            return b"s"
        if abs(y) >= abs(x):
            return b"f" if y < 0 else b"b"
        return b"l" if x < 0 else b"r"


def find_port(list_ports):
    ports = list(list_ports.comports())
    matches = [p.device for p in ports if any(
        name in (p.description or "").lower()
        for name in ("arduino", "ch340", "usb serial", "usb-serial")
    )]
    if len(matches) == 1:
        return matches[0]
    if not matches and len(ports) == 1:
        return ports[0].device
    raise RuntimeError("Cannot select the Arduino. Use --port with its serial port.")


def handshake(link):
    """Old firmware must never receive movement commands."""
    time.sleep(2)
    link.reset_input_buffer()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        link.write(b"G")
        until = time.monotonic() + 0.35
        while time.monotonic() < until:
            if link.readline().strip() == b"GAMEPAD_READY":
                link.write(b"s")
                return
    raise RuntimeError("No GAMEPAD_READY reply. Upload the updated jarvis.ino first.")


def read_controls(pygame, pad):
    x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32768
    y = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32768
    # D-pad overrides the stick. Opposite directions cancel.
    dx = int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT)) - int(
        pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT))
    dy = int(pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_DOWN)) - int(
        pad.get_button(pygame.CONTROLLER_BUTTON_DPAD_UP))
    if dx or dy:
        x, y = dx, dy
    return x, y, pad.get_button(pygame.CONTROLLER_BUTTON_LEFTSHOULDER), pad.get_button(
        pygame.CONTROLLER_BUTTON_B)


def run(port=None):
    # Use a headless SDL display for the event queue, even over SSH.
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")
    import pygame
    from pygame._sdl2 import controller
    import serial
    from serial.tools import list_ports

    pygame.display.init()
    pygame.display.set_mode((1, 1))
    controller.init()
    pad = None
    gate = DriveGate()
    link = None
    compatible = False
    last_message = None
    firmware_buffer = b""
    try:
        port = port or find_port(list_ports)
        kwargs = {"exclusive": True} if os.name == "posix" else {}
        link = serial.Serial(port, baudrate=9600, timeout=0.05,
                             write_timeout=0.1, **kwargs)
        handshake(link)
        compatible = True
        print(f"Arduino ready on {port}. Pair or plug in one gamepad.")
        last_tick = time.monotonic()
        while True:
            tick = time.monotonic()
            if tick - last_tick > MAX_LOOP_GAP:
                gate.reset()
                link.write(b"s")
            last_tick = tick
            pygame.event.get()
            # If SDL reports a disconnected device, stop before selecting another.
            if pad is not None and not pad.attached():
                link.write(b"s")
                pad.quit()
                pad = None
                gate.reset()
                last_message = None
                print("Controller disconnected. Motors disabled.")
            if pad is None:
                candidates = [i for i in range(controller.get_count())
                              if controller.is_controller(i)]
                if len(candidates) == 1:
                    idx = candidates[0]
                    try:
                        candidate = controller.Controller(idx)
                        mapping = candidate.get_mapping()
                        required = {"leftx", "lefty", "leftshoulder", "b"}
                        if not required.issubset(mapping):
                            candidate.quit()
                            message = "Gamepad lacks the required SDL mapping."
                        else:
                            pad = candidate
                            gate.reset()
                            message = (f"Connected: {controller.name_forindex(idx)}. "
                                       "Release LB and center the stick. Hold LB to drive.")
                    except pygame.error:
                        message = "Waiting for controller..."
                elif len(candidates) > 1:
                    message = "Connect only one controller."
                else:
                    message = "Waiting for a supported controller..."
                if message != last_message:
                    print(message)
                    last_message = message
            # Read firmware messages without blocking the control loop.
            if link.in_waiting:
                firmware_buffer += link.read(min(link.in_waiting, 256))
                while b"\n" in firmware_buffer:
                    line, firmware_buffer = firmware_buffer.split(b"\n", 1)
                    if line.strip() == b"GAMEPAD_TIMEOUT":
                        gate.reset()
                        link.write(b"s")
                firmware_buffer = firmware_buffer[-256:]
            command = b"s"
            if pad is not None:
                try:
                    command = gate.command(*read_controls(pygame, pad))
                    if not pad.attached():
                        gate.reset()
                        command = b"s"
                except pygame.error:
                    gate.reset()
                    command = b"s"
            link.write(command)
            time.sleep(max(0, PERIOD - (time.monotonic() - tick)))
    finally:
        if link is not None:
            try:
                if compatible:
                    link.write(b"sQ")
                else:
                    link.write(b"S")
            except serial.SerialException:
                pass
            finally:
                link.close()
        if pad is not None:
            pad.quit()
        controller.quit()
        pygame.display.quit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", help="Arduino USB serial port")
    args = parser.parse_args()

    def exit_on_term(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, exit_on_term)
    try:
        run(args.port)
    except KeyboardInterrupt:
        print("Controller mode stopped.")
    except (RuntimeError, ImportError, OSError) as exc:
        parser.exit(1, f"Controller mode: {exc}\n")


if __name__ == "__main__":
    main()
