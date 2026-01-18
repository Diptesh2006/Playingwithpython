import socket
import threading
import argparse
import sys
import time

RESET = "\033[0m"
BOLD = "\033[1m"
GREEN = "\033[32m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RED = "\033[31m"
MAGENTA = "\033[35m"

def ts():
    return time.strftime("%H:%M:%S")

def c(color, text):
    return f"{color}{text}{RESET}"

class IRCClient:
    def __init__(self, server, port, nick, channel):
        self.server = server
        self.port = port
        self.nick = nick
        self.channel = channel
        self.sock = None
        self.connected = False
        self._stop = False
        self._recv_buffer = ""

    def send_raw(self, line):
        if not self.connected:
            return
        if not line.endswith("\r\n"):
            line += "\r\n"
        try:
            self.sock.sendall(line.encode("utf-8", errors="ignore"))
        except Exception:
            self.connected = False

    def send_privmsg(self, target, msg):
        self.send_raw(f"PRIVMSG {target} :{msg}")

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.server, self.port))
        self.connected = True

        self.send_raw(f"NICK {self.nick}")
        self.send_raw(f"USER {self.nick} 0 * :{self.nick}")

    def join_channel(self, ch):
        self.channel = ch
        self.send_raw(f"JOIN {ch}")

    def quit(self, msg="bye"):
        if self.connected:
            self.send_raw(f"QUIT :{msg}")
        self._stop = True
        self.connected = False
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass

    def _handle_line(self, line):
        line = line.strip("\r\n")
        if not line:
            return

        # PING -> PONG
        if line.startswith("PING "):
            token = line.split(" ", 1)[1]
            self.send_raw(f"PONG {token}")
            print(f"[{ts()}] {c(YELLOW,'PING')} -> {c(YELLOW,'PONG')}")
            return

        prefix = ""
        trailing = ""
        cmd = ""
        params = []

        rest = line
        if rest.startswith(":"):
            prefix, rest = rest[1:].split(" ", 1)

        if " :" in rest:
            rest, trailing = rest.split(" :", 1)

        parts = rest.split()
        if not parts:
            return

        cmd = parts[0].upper()
        params = parts[1:]

        # Display some useful messages
        if cmd == "PRIVMSG" and len(params) >= 2:
            target = params[0]
            msg = trailing
            nick = prefix.split("!")[0] if prefix else "?"
            who = c(CYAN, nick)
            where = c(MAGENTA, target)
            print(f"[{ts()}] {where} {who}: {msg}")
            return

        if cmd == "JOIN":
            nick = prefix.split("!")[0] if prefix else "?"
            joined = trailing if trailing else (params[0] if params else "")
            print(f"[{ts()}] {c(GREEN,'*')} {nick} joined {joined}")
            return

        # Print server notices / replies minimally (optional)
        if cmd in ("NOTICE", "ERROR"):
            msg = trailing if trailing else " ".join(params)
            print(f"[{ts()}] {c(RED,cmd)} {msg}")
            return

        # Ignore everything else safely
        # (You can uncomment to debug)
        # print(f"[{ts()}] {c(YELLOW,'RAW')} {line}")

    def recv_loop(self):
        try:
            while not self._stop and self.connected:
                data = self.sock.recv(4096)
                if not data:
                    break
                self._recv_buffer += data.decode("utf-8", errors="ignore")

                while "\n" in self._recv_buffer:
                    line, self._recv_buffer = self._recv_buffer.split("\n", 1)
                    self._handle_line(line)
        except Exception:
            pass
        finally:
            self.connected = False
            self._stop = True

    def input_loop(self):
        print(f"[{ts()}] {c(GREEN,'Connected')} to {self.server}:{self.port} as {self.nick}")
        if self.channel:
            self.join_channel(self.channel)
            print(f"[{ts()}] {c(GREEN,'Joining')} {self.channel}")

        while not self._stop:
            try:
                s = sys.stdin.readline()
                if not s:
                    break
                s = s.rstrip("\n")

                if not s:
                    continue

                if s.startswith("/quit"):
                    self.quit("quit")
                    break

                if s.startswith("/join "):
                    ch = s.split(" ", 1)[1].strip()
                    if ch:
                        self.join_channel(ch)
                        print(f"[{ts()}] {c(GREEN,'Joining')} {ch}")
                    continue

                # normal chat message
                if self.channel:
                    self.send_privmsg(self.channel, s)
                else:
                    print(f"[{ts()}] {c(RED,'Not in a channel. Use /join #channel')}")
            except KeyboardInterrupt:
                self.quit("ctrl-c")
                break

def main():
    ap = argparse.ArgumentParser(description="Minimal IRC client (raw sockets only)")
    ap.add_argument("--server", default="irc.libera.chat")
    ap.add_argument("--port", type=int, default=6667)
    ap.add_argument("--nick", default="pyMiniUser")
    ap.add_argument("--channel", default="#test")
    args = ap.parse_args()

    client = IRCClient(args.server, args.port, args.nick, args.channel)
    client.connect()

    t = threading.Thread(target=client.recv_loop, daemon=True)
    t.start()

    client.input_loop()
    client.quit()

if __name__ == "__main__":
    main()
