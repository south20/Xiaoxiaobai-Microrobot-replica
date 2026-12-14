#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local provisioning over a single Wi-Fi radio on Radxa OS Bookworm."""
import html
import ipaddress
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import parse_qs

import dbus

BASE = Path(__file__).resolve().parent
KEY = Path("/etc/xiaoxiaobai-ap.key")
AP_NAME = "XiaoXiaoBai-Setup"
AP_IP = "192.168.4.1"
AP_ID = "54a70f0d-4786-43b3-beba-02817c158029"
NM = "org.freedesktop.NetworkManager"
SETTINGS = NM + ".Settings"
WIFI = "802-11-wireless"
SEC = WIFI + "-security"


def cli(*args, wait=10, required=True):
    result = subprocess.run(["nmcli", "--wait", str(wait), "--escape", "no", *args],
                            capture_output=True, text=True, timeout=wait+5,
                            env=dict(os.environ, LC_ALL="C"))
    if required:
        result.check_returncode()
    return result.stdout.rstrip("\n")


def wifi_device():
    for line in cli("-g", "DEVICE,TYPE,STATE", "device", "status").splitlines():
        dev, kind, state = line.split(":", 2)
        if kind == "wifi" and state != "unmanaged":
            return dev
    return None


def active(dev):
    for line in cli("-g", "DEVICE,UUID", "connection", "show", "--active").splitlines():
        name, _, key = line.partition(":")
        if name == dev and key:
            return key
    return ""


def has_ipv4(dev):
    for addr in cli("-g", "IP4.ADDRESS", "device", "show", dev).splitlines():
        try:
            ip = ipaddress.ip_interface(addr).ip
        except ValueError:
            continue
        if ip.version == 4 and not ip.is_link_local and not ip.is_loopback:
            return True
    return False


def online(dev):
    return active(dev) not in ("", AP_ID) and has_ipv4(dev)


def scan(dev):
    # Scan before AP mode, so no concurrent AP/STA support is required.
    try:
        data = cli("-g", "SSID", "device", "wifi", "list", "ifname", dev,
                   "--rescan", "yes", required=False, wait=15)
    except subprocess.TimeoutExpired:
        return []
    return list(dict.fromkeys(x for x in data.splitlines() if x and x != AP_NAME))[:48]


def profile(ssid, password, *, ap=False, hidden=False, sae=False):
    # No key ever appears in command line arguments. Do not write failed attempts.
    cfg = {
        "connection": {"type": WIFI, "id": AP_NAME if ap else "XXB-" + uuid.uuid4().hex[:10],
                       "uuid": AP_ID if ap else str(uuid.uuid4()), "autoconnect": False},
        WIFI: {"ssid": dbus.ByteArray(ssid.encode()), "mode": "ap" if ap else "infrastructure",
               "security": SEC, "hidden": hidden},
        SEC: {"key-mgmt": "sae" if sae else "wpa-psk", "psk": password},
        "ipv4": {"method": "auto", "may-fail": False},
        "ipv6": {"method": "auto", "may-fail": True},
    }
    if ap:
        cfg[WIFI].update(band="bg", channel=dbus.UInt32(6))
        cfg[SEC].update(proto=dbus.Array(["rsn"], signature="s"), pmf=dbus.Int32(1))
        cfg["ipv4"] = {"method": "manual", "never-default": True,
                       "address-data": dbus.Array([dbus.Dictionary(
                           {"address": AP_IP, "prefix": dbus.UInt32(24)}, signature="sv")],
                           signature="a{sv}")}
        cfg["ipv6"] = {"method": "disabled"}
    return dbus.Dictionary({k: dbus.Dictionary(v, signature="sv") for k, v in cfg.items()},
                           signature="sa{sv}")


def temporary(cfg):
    bus = dbus.SystemBus()
    settings = dbus.Interface(bus.get_object(NM, "/org/freedesktop/NetworkManager/Settings"), SETTINGS)
    path = settings.AddConnectionUnsaved(cfg)
    return dbus.Interface(bus.get_object(NM, path), SETTINGS + ".Connection")


def activate(dev, cfg):
    cli("connection", "up", "uuid", cfg["connection"]["uuid"], "ifname", dev, wait=40)


def join(dev, params):
    cfg = profile(**params)
    con = temporary(cfg)
    saved = False
    try:
        activate(dev, cfg)
        if active(dev) != cfg["connection"]["uuid"] or not has_ipv4(dev):
            return False
        cfg["connection"]["autoconnect"] = True
        cfg["connection"]["autoconnect-priority"] = dbus.Int32(100)
        con.Update(cfg)
        saved = True
        return True
    finally:
        if not saved:
            con.Delete()


def parse(body, token):
    fields = parse_qs(body.decode(), keep_blank_values=True, max_num_fields=8, errors="strict")
    if fields.get("token") != [token] or any(len(v) != 1 for v in fields.values()):
        raise ValueError
    ssid = fields.get("ssid", [""])[0]
    password = fields.get("password", [""])[0]
    if not 1 <= len(ssid.encode()) <= 32 or ssid == AP_NAME:
        raise ValueError
    if not 8 <= len(password.encode()) <= 63 or any(ord(c) < 32 for c in ssid+password):
        raise ValueError
    return dict(ssid=ssid, password=password, hidden="hidden" in fields, sae="sae" in fields)


class Page(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(4)

    def send(self, code, content):
        body = content.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def host_ok(self):
        return self.headers.get("Host") in (AP_IP, AP_IP + ":80")

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, "请访问 http://192.168.4.1/")
        if self.path == "/ui.js":
            body = (BASE/"ui.js").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if self.path != "/":
            return self.send(404, "")
        return self.send(200, self.server.page)

    def do_POST(self):
        if (self.path != "/join" or not self.host_ok() or
            self.headers.get("Origin", "http://"+AP_IP) != "http://"+AP_IP):
            return self.send(403, "")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError
            params = parse(self.rfile.read(size), self.server.token)
        except (ValueError, UnicodeError):
            return self.send(400, '<meta charset="utf-8">请确认网络名和 8–63 字节的密码。<a href="/">返回重试</a>')
        with self.server.lock:
            if self.server.pending is not None:
                return self.send(409, "正在连接，请稍候。")
            self.server.pending = params
        self.send(200, (BASE/"joining.html").read_text())


class Portal(ThreadingHTTPServer):
    def __init__(self, dev, networks, failed):
        self.lock = Lock()
        self.pending = None
        self.token = secrets.token_urlsafe(32)
        options = "".join('<option value="'+html.escape(n, quote=True)+'"></option>' for n in networks)
        notice = "上次未连接成功，请检查密码、信号和安全模式。" if failed else ""
        self.page = (BASE/"index.html").read_text().replace("@TOKEN@", self.token).replace(
            "@NOTICE@", notice).replace("@OPTIONS@", options)
        super().__init__((AP_IP, 80), Page, bind_and_activate=False)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, dev.encode()+b"\0")
        self.server_bind()
        self.server_activate()
        self.timeout = .5


def offer(dev, networks, failed):
    cfg = profile(AP_NAME, KEY.read_text().strip(), ap=True)
    con = temporary(cfg)
    try:
        activate(dev, cfg)
        with Portal(dev, networks, failed) as server:
            # Local DHCP only. No forwarding, DNS interception or uplink required.
            dhcp = subprocess.Popen(["/usr/sbin/dnsmasq", "--keep-in-foreground", "--conf-file=/dev/null",
                "--pid-file=", "--port=0", "--bind-interfaces", "--interface="+dev, "--except-interface=lo",
                "--dhcp-range=192.168.4.20,192.168.4.150,255.255.255.0,15m",
                "--dhcp-option=3", "--dhcp-option=6", "--leasefile-ro", "--log-facility=-"])
            try:
                print("Setup AP active on", dev, flush=True)
                check = time.monotonic()+5
                while server.pending is None:
                    server.handle_request()
                    if dhcp.poll() is not None:
                        raise RuntimeError("DHCP exited")
                    if time.monotonic() >= check:
                        if active(dev) != AP_ID:
                            raise RuntimeError("AP disconnected")
                        check = time.monotonic()+5
                time.sleep(2)
                return server.pending
            finally:
                dhcp.terminate()
                dhcp.wait(timeout=5)
    finally:
        con.Delete()


def main():
    signal.signal(signal.SIGTERM, lambda *_: exit(0))
    cli("radio", "wifi", "on")
    # Remove a leftover in-memory hotspot if the previous process crashed.
    cli("connection", "delete", "uuid", AP_ID, required=False)
    dev = wifi_device()
    if not dev:
        raise RuntimeError("Waiting for Wi-Fi adapter")
    failed = False
    while True:
        # Allow NetworkManager time to reconnect to known profiles at boot or after signal loss.
        until = time.monotonic() + (3 if failed else 40)
        while time.monotonic() < until:
            if online(dev):
                failed = False
                until = time.monotonic() + 40
            time.sleep(2)
        networks = scan(dev)
        if online(dev):
            continue
        params = offer(dev, networks, failed)
        try:
            failed = not join(dev, params)
        except (dbus.DBusException, subprocess.SubprocessError, OSError):
            failed = True
        del params
        print("Wi-Fi attempt failed" if failed else "Wi-Fi saved", flush=True)


if __name__ == "__main__":
    main()
