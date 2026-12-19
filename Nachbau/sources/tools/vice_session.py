#!/usr/bin/env python3
"""Start VICE and control its text monitor in the same process/network namespace.

Import ViceSession, or run this file and send JSON commands on stdin.
Examples: {"cmd":"r"}, {"cmd":"m 0400 041f"}, {"run_seconds":0.5},
          {"cmd":"screenshot \"/absolute/file.png\" 2"}, {"quit":true}.
The returned monitor text is unmodified. No game-specific patches are applied.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import select
import socket
import subprocess
import sys
import time

PROMPT = re.compile(rb"\((?:C|8|9|10|11):\$[0-9a-fA-F]+\) $", re.M)


class ViceSession:
    def __init__(self, extra=(), port=6523, log=None, startup_timeout=10, executable=None):
        root = Path(__file__).resolve().parent
        self.log_path = Path(log or root / "probes" / f"session-{port}.log")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_path.open("wb")
        self.transcript = self.log_path.with_suffix(".monitor.jsonl").open("w")
        self.process = subprocess.Popen(
            [str(executable or root / "x64sc"), "-remotemonitor", "-remotemonitoraddress",
             f"ip4://127.0.0.1:{port}", *map(str, extra)],
            stdout=self.log_file, stderr=subprocess.STDOUT)
        self.sock = None
        deadline = time.monotonic() + startup_timeout
        while time.monotonic() < deadline:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=.2)
                break
            except OSError:
                if self.process.poll() is not None:
                    raise RuntimeError(f"VICE exited: {self.process.returncode}; see {self.log_path}")
                time.sleep(.05)
        if self.sock is None:
            self.close()
            raise TimeoutError(f"Monitor not listening; see {self.log_path}")
        self.running = True
        self.initial = self.command("")

    def read_prompt(self, timeout=10):
        data = bytearray()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready = select.select([self.sock], [], [], max(0, deadline-time.monotonic()))[0]
            if not ready:
                break
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError(data.decode("latin1"))
            data.extend(chunk)
            if PROMPT.search(data):
                # Drain a possible initial second prompt before sending a command.
                while select.select([self.sock], [], [], .01)[0]:
                    more = self.sock.recv(65536)
                    if not more:
                        break
                    data.extend(more)
                self.running = False
                return data.decode("latin1")
        raise TimeoutError(data.decode("latin1"))

    def command(self, text, timeout=10):
        if self.running and text:
            self.sock.sendall(b"\n")
            self.read_prompt(timeout)
        self.sock.sendall(text.encode("latin1") + b"\n")
        result = self.read_prompt(timeout)
        self.transcript.write(json.dumps({"command": text, "response": result}) + "\n")
        self.transcript.flush()
        return result

    def resume(self):
        self.sock.sendall(b"x\n")
        self.running = True
        self.transcript.write(json.dumps({"command": "x", "response": "running"}) + "\n")
        self.transcript.flush()

    def joystick(self, pressed=0, port=2):
        """Set active joystick buttons: up=1, down=2, left=4, right=8, fire=16.

        Uses VICE's simulated physical port, not game-memory modification.
        Configures the selected port to IO-simulation device 37.
        """
        if port not in (1, 2) or not 0 <= pressed <= 31:
            raise ValueError("port must be 1 or 2, pressed must fit five bits")
        self.command(f'resourceset "JoyPort{port}Device" "37"')
        # Request inactive upper lines as well. VICE 3.9 IO-simulation device
        # 37 internally masks this value to five bits, however: this helper
        # must not be used as a keyboard substitute, and its upper-line
        # behavior must be accounted for in hardware-faithful input tests.
        return self.command(f"jpdb {port - 1} ${255 ^ pressed:02x}")

    def step(self, count=1, timeout=30):
        """Advance a reproducible number of CPU instructions (step into)."""
        if not 1 <= count <= 0x7fffffff:
            raise ValueError("count out of range")
        return self.command(f"z ${count:x}", timeout)

    def screenshot(self, path):
        return self.command(f'screenshot "{Path(path).resolve()}" 2')

    def snapshot(self, path):
        return self.command(f'dump "{Path(path).resolve()}"')

    def run_seconds(self, seconds):
        if not 0 <= seconds <= 60:
            raise ValueError("Choose a finite interval between 0 and 60 seconds")
        self.resume()
        time.sleep(seconds)
        return self.command("")

    def close(self):
        if self.sock is not None:
            try:
                self.sock.sendall(b"quit\n")
            except OSError:
                pass
            self.sock.close()
            self.sock = None
        if self.process.poll() is None:
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
        self.log_file.close()
        self.transcript.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=6523)
    parser.add_argument("--log")
    parser.add_argument("--vice", help="External x64sc executable or configured wrapper")
    parser.add_argument("vice_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    extra = args.vice_args[1:] if args.vice_args[:1] == ["--"] else args.vice_args
    with ViceSession(extra, args.port, args.log, executable=args.vice) as vice:
        print(json.dumps({"ready": True, "response": vice.initial}), flush=True)
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if request.get("quit"):
                    break
                if "run_seconds" in request:
                    output = vice.run_seconds(float(request["run_seconds"]))
                elif "joystick" in request:
                    output = vice.joystick(int(request["joystick"]), int(request.get("port", 2)))
                elif "step" in request:
                    output = vice.step(int(request["step"]), request.get("timeout", 30))
                elif request.get("resume"):
                    vice.resume()
                    output = "running"
                else:
                    output = vice.command(request.get("cmd", ""), request.get("timeout", 10))
                print(json.dumps({"ok": True, "response": output}), flush=True)
            except Exception as error:
                print(json.dumps({"ok": False, "error": str(error)}), flush=True)


if __name__ == "__main__":
    main()
