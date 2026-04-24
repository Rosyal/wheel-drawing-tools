#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
局域网 HTTP 服务：浏览器打开即可下载目录下的 APK。
仅依赖 Python 标准库。默认从当前用户桌面列出 APK；默认监听 0.0.0.0，手机与电脑需在同一 Wi‑Fi/网段。
"""

from __future__ import annotations

import argparse
import http.server
import os
import socket
import socketserver
import sys


def _local_ipv4_addresses() -> list[str]:
    """本机常见局域网 IPv4（排除回环）。"""
    ips: set[str] = set()
    for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
        ip = info[4][0]
        if not ip.startswith("127."):
            ips.add(ip)
    # 再试一次 UDP connect 取主网卡（部分环境 hostname 不准）
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if not ip.startswith("127."):
            ips.add(ip)
    except OSError:
        pass
    return sorted(ips)


def _desktop_dir() -> str:
    """当前用户桌面路径（兼容英文 Desktop / 中文 桌面）。"""
    home = os.path.expanduser("~")
    for name in ("Desktop", "桌面"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return p
    return os.path.join(home, "Desktop")


class APKRequestHandler(http.server.SimpleHTTPRequestHandler):
    """为 .apk 设置安卓安装包 MIME，便于部分浏览器识别。"""

    extensions_map = {
        **getattr(http.server.SimpleHTTPRequestHandler, "extensions_map", {}),
        ".apk": "application/vnd.android.package-archive",
    }

    def end_headers(self) -> None:
        # 减少缓存，换包后刷新即拿到新文件
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format: str, *args) -> None:
        # 单行访问日志到 stderr
        sys.stderr.write("%s - - [%s] %s\n" % (self.address_string(), self.log_date_time_string(), format % args))


def main() -> int:
    parser = argparse.ArgumentParser(description="局域网 APK 下载 HTTP 服务")
    parser.add_argument(
        "-d",
        "--dir",
        default=None,
        help="存放 APK 的目录（默认: 当前用户桌面）",
    )
    parser.add_argument("-p", "--port", type=int, default=8765, help="端口（默认: 8765）")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="监听地址，0.0.0.0 表示所有网卡（默认）",
    )
    args = parser.parse_args()

    if args.dir:
        root = os.path.abspath(os.path.expanduser(args.dir))
    else:
        root = os.path.abspath(_desktop_dir())

    if not os.path.isdir(root):
        if args.dir is not None:
            os.makedirs(root, exist_ok=True)
            print(f"已创建目录: {root}，请将 .apk 放入该目录后刷新页面。", file=sys.stderr)
        else:
            print(f"未找到桌面目录（已尝试 Desktop / 桌面）: {root}", file=sys.stderr)
            return 1

    os.chdir(root)

    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.TCPServer((args.host, args.port), APKRequestHandler)
    except OSError as e:
        print(f"无法启动服务 ({args.host}:{args.port}): {e}", file=sys.stderr)
        return 1

    ips = _local_ipv4_addresses()
    print("服务已启动。将 APK 放在目录:", root, file=sys.stderr)
    print("本机访问: http://127.0.0.1:%d/" % args.port, file=sys.stderr)
    for ip in ips:
        print("局域网访问: http://%s:%d/" % (ip, args.port), file=sys.stderr)
    print("用手机浏览器打开上述地址，点击 .apk 即可下载。", file=sys.stderr)
    print("按 Ctrl+C 停止。", file=sys.stderr)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。", file=sys.stderr)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
