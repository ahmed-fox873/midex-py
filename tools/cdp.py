#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عميل CDP صغير بلا مكتبات: يفتح صفحة، ينفّذ JavaScript، ويأخذ لقطة.

الاستخدام:
    python3 cdp.py open <url>
    python3 cdp.py eval <file.js> [--wait selector] [--timeout 60]
    python3 cdp.py shot <out.png> [--width 344] [--height 780]
"""
import base64
import json
import os
import socket
import struct
import sys
import time
import urllib.parse
import urllib.request

PORT = int(os.environ.get("CDP_PORT", "9222"))


def http(path, method="GET"):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path), method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


class WS:
    def __init__(self, url):
        u = urllib.parse.urlparse(url)
        self.sock = socket.create_connection((u.hostname, u.port or 80), timeout=120)
        key = base64.b64encode(os.urandom(16)).decode()
        req = ("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n") % (u.path, u.hostname, u.port or 80, key)
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self.buf = buf.split(b"\r\n\r\n", 1)[1]
        self.next_id = 0

    def _recv(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise IOError("closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        mask = os.urandom(4)
        header = bytearray([0x81])
        ln = len(data)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", ln)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", ln)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def recv(self):
        b1, b2 = self._recv(2)
        ln = b2 & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._recv(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._recv(8))[0]
        payload = self._recv(ln)
        return json.loads(payload.decode("utf-8"))

    def call(self, method, params=None, timeout=120):
        self.next_id += 1
        mid = self.next_id
        self.send({"id": mid, "method": method, "params": params or {}})
        t0 = time.time()
        while time.time() - t0 < timeout:
            msg = self.recv()
            if msg.get("id") == mid:
                return msg
        raise TimeoutError(method)


def main():
    cmd = sys.argv[1]
    if cmd == "open":
        url = sys.argv[2]
        tabs = http("/json/list")
        page = next((t for t in tabs if t.get("type") == "page"), None)
        if not page:
            page = http("/json/new?" + urllib.parse.quote(url, safe=":/?=&%"), "PUT")
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Page.enable")
        ws.call("Runtime.enable")
        ws.call("Network.enable")
        ws.call("Network.setCacheDisabled", {"cacheDisabled": True})
        ws.call("Page.navigate", {"url": url})
        print(json.dumps({"ok": True, "url": url}))
        return
    if cmd == "eval":
        path = sys.argv[2]
        expr = open(path, encoding="utf-8").read()
        tabs = http("/json/list")
        page = next(t for t in tabs if t.get("type") == "page")
        ws = WS(page["webSocketDebuggerUrl"])
        res = ws.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        out = res.get("result", {}).get("result", {})
        val = out.get("value")
        if isinstance(val, str):
            print(val)
        else:
            print(json.dumps(val, ensure_ascii=False))
        if res.get("result", {}).get("exceptionDetails"):
            print("EXCEPTION: " + json.dumps(res["result"]["exceptionDetails"], ensure_ascii=False)[:800])
        return
    if cmd == "shot":
        out = sys.argv[2]
        w = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 344
        h = int(sys.argv[sys.argv.index("--height") + 1]) if "--height" in sys.argv else 780
        tabs = http("/json/list")
        page = next(t for t in tabs if t.get("type") == "page")
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 2, "mobile": True})
        res = ws.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True})
        data = base64.b64decode(res["result"]["data"])
        open(out, "wb").write(data)
        print(json.dumps({"ok": True, "path": out, "bytes": len(data)}))
        return
    if cmd == "size":
        w = int(sys.argv[2]); h = int(sys.argv[3])
        tabs = http("/json/list")
        page = next(t for t in tabs if t.get("type") == "page")
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 2, "mobile": True})
        print(json.dumps({"ok": True}))
        return
    raise SystemExit("unknown command")


if __name__ == "__main__":
    main()
