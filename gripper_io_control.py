#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import socket
import struct
import time
from typing import List, Tuple


class ModbusTCPClient:
    def __init__(self, host: str, port: int = 502, unit_id: int = 1, timeout: float = 2.0):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self._tid = 1
        self.sock = None

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        self.sock.settimeout(self.timeout)

    def close(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            finally:
                self.sock = None

    def _next_tid(self) -> int:
        self._tid = (self._tid + 1) & 0xFFFF
        if self._tid == 0:
            self._tid = 1
        return self._tid

    def _send_pdu(self, pdu: bytes) -> bytes:
        if not self.sock:
            raise RuntimeError("Socket not connected")
        tid = self._next_tid()
        mbap = struct.pack(">HHHB", tid, 0, len(pdu) + 1, self.unit_id)
        self.sock.sendall(mbap + pdu)
        header = self._recv_exact(7)
        _, _, length, _ = struct.unpack(">HHHB", header)
        body = self._recv_exact(length - 1)
        return body

    def _recv_exact(self, n: int) -> bytes:
        chunks = []
        remain = n
        while remain > 0:
            data = self.sock.recv(remain)
            if not data:
                raise RuntimeError("Connection closed by peer")
            chunks.append(data)
            remain -= len(data)
        return b"".join(chunks)

    def write_single_coil(self, coil_addr_0based: int, on: bool) -> None:
        val = 0xFF00 if on else 0x0000
        pdu = struct.pack(">BHH", 0x05, coil_addr_0based, val)
        resp = self._send_pdu(pdu)
        if len(resp) < 5 or resp[0] == (0x05 | 0x80):
            raise RuntimeError(f"Write coil failed, resp={resp.hex()}")

    def read_coils(self, start_addr_0based: int, count: int) -> List[bool]:
        pdu = struct.pack(">BHH", 0x01, start_addr_0based, count)
        resp = self._send_pdu(pdu)
        if len(resp) < 3 or resp[0] == (0x01 | 0x80):
            raise RuntimeError(f"Read coils failed, resp={resp.hex()}")
        byte_count = resp[1]
        payload = resp[2 : 2 + byte_count]
        bits: List[bool] = []
        for i in range(count):
            b = payload[i // 8]
            bits.append(bool((b >> (i % 8)) & 0x01))
        return bits


def io_to_addr(io_index_1based: int) -> int:
    if io_index_1based < 1:
        raise ValueError("IO index must be >= 1")
    return io_index_1based - 1


def detect_gripper(client: ModbusTCPClient, io_open_close: int, io_clamp: int) -> Tuple[bool, str]:
    try:
        addrs = sorted({io_to_addr(io_open_close), io_to_addr(io_clamp)})
        start = addrs[0]
        count = addrs[-1] - start + 1
        states = client.read_coils(start, count)
        state_map = {start + i: states[i] for i in range(count)}
        s1 = state_map[io_to_addr(io_open_close)]
        s2 = state_map[io_to_addr(io_clamp)]
        return True, f"IO{io_open_close}={int(s1)}, IO{io_clamp}={int(s2)}"
    except Exception as exc:
        return False, f"detect failed: {exc}"


def do_action(
    client: ModbusTCPClient,
    action: str,
    io_open_close: int,
    io_clamp: int,
    rm_io_open: int,
    rm_io_close: int,
    delay_ms: int,
) -> None:
    a1 = io_to_addr(io_open_close)
    a2 = io_to_addr(io_clamp)
    r1 = io_to_addr(rm_io_open)
    r3 = io_to_addr(rm_io_close)

    if action == "open":
        client.write_single_coil(a1, True)
        client.write_single_coil(a2, False)
    elif action == "close":
        client.write_single_coil(a1, False)
        client.write_single_coil(a2, True)
    elif action == "clamp":
        client.write_single_coil(a2, True)
    elif action == "release":
        client.write_single_coil(a2, False)
    elif action == "rm_open":
        client.write_single_coil(r1, True)
        client.write_single_coil(r3, False)
    elif action == "rm_close":
        client.write_single_coil(r1, False)
        client.write_single_coil(r3, True)
    else:
        raise ValueError(f"Unsupported action: {action}")

    if delay_ms > 0:
        time.sleep(delay_ms / 1000.0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Robot IO gripper control via Modbus/TCP")
    parser.add_argument("--ip", required=True, help="Robot controller IP")
    parser.add_argument("--port", type=int, default=502, help="Modbus TCP port")
    parser.add_argument("--unit-id", type=int, default=1, help="Modbus unit id")
    parser.add_argument("--timeout", type=float, default=2.0, help="Socket timeout seconds")
    parser.add_argument("--io-open-close", type=int, default=1, help="Gripper open/close IO channel (1-based)")
    parser.add_argument("--io-clamp", type=int, default=2, help="Gripper clamp IO channel (1-based)")
    parser.add_argument("--rm-io-open", type=int, default=1, help="RM open IO channel (1-based)")
    parser.add_argument("--rm-io-close", type=int, default=3, help="RM close IO channel (1-based)")
    parser.add_argument("--delay-ms", type=int, default=0, help="Delay after action in ms")
    parser.add_argument(
        "--action",
        choices=["open", "close", "clamp", "release", "set", "detect", "rm_open", "rm_close", "rm_detect"],
        default="detect",
        help="Action type",
    )
    parser.add_argument("--io", type=int, default=1, help="When action=set: IO channel (1-based)")
    parser.add_argument("--value", type=int, choices=[0, 1], default=1, help="When action=set: output value")
    args = parser.parse_args()

    client = ModbusTCPClient(args.ip, args.port, args.unit_id, args.timeout)
    try:
        print(f"[INFO] Connecting {args.ip}:{args.port} unit={args.unit_id} ...")
        client.connect()
        print("[INFO] Connected")

        if args.action == "detect":
            ok, msg = detect_gripper(client, args.io_open_close, args.io_clamp)
            if ok:
                print(f"[OK] Gripper IO reachable: {msg}")
                return 0
            print(f"[ERROR] {msg}")
            return 2
        if args.action == "rm_detect":
            ok, msg = detect_gripper(client, args.rm_io_open, args.rm_io_close)
            if ok:
                print(f"[OK] RM IO reachable: {msg}")
                return 0
            print(f"[ERROR] {msg}")
            return 2

        if args.action == "set":
            client.write_single_coil(io_to_addr(args.io), bool(args.value))
            print(f"[OK] Set IO{args.io}={args.value}")
            return 0

        do_action(
            client,
            args.action,
            args.io_open_close,
            args.io_clamp,
            args.rm_io_open,
            args.rm_io_close,
            args.delay_ms,
        )
        if args.action.startswith("rm_"):
            ok, msg = detect_gripper(client, args.rm_io_open, args.rm_io_close)
        else:
            ok, msg = detect_gripper(client, args.io_open_close, args.io_clamp)
        if ok:
            print(f"[OK] Action={args.action}, state: {msg}")
            return 0
        print(f"[WARN] Action sent, but readback failed: {msg}")
        return 1
    except Exception as exc:
        print(f"[ERROR] {exc}")
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
