#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import socket
import struct
import time
from typing import Dict, List, Optional


class ModbusTCPClient:
    def __init__(self, host: str, port: int = 502, unit_id: int = 1, timeout: float = 1.0):
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self._tid = 0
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

    def _recv_exact(self, n: int) -> bytes:
        chunks = []
        remain = n
        while remain > 0:
            data = self.sock.recv(remain)
            if not data:
                raise RuntimeError('Connection closed by peer')
            chunks.append(data)
            remain -= len(data)
        return b''.join(chunks)

    def _send_pdu(self, pdu: bytes) -> bytes:
        if not self.sock:
            raise RuntimeError('Socket not connected')
        tid = self._next_tid()
        mbap = struct.pack('>HHHB', tid, 0, len(pdu) + 1, self.unit_id)
        self.sock.sendall(mbap + pdu)
        header = self._recv_exact(7)
        _, _, length, _ = struct.unpack('>HHHB', header)
        body = self._recv_exact(length - 1)
        return body

    def read_bits(self, function_code: int, start_addr: int, count: int) -> List[int]:
        pdu = struct.pack('>BHH', function_code, start_addr, count)
        resp = self._send_pdu(pdu)
        if len(resp) < 3:
            raise RuntimeError(f'Invalid response for FC{function_code}: {resp.hex()}')
        if resp[0] == (function_code | 0x80):
            raise RuntimeError(f'Invalid response for FC{function_code}: {resp.hex()}')
        byte_count = resp[1]
        payload = resp[2:2 + byte_count]
        out = []
        for i in range(count):
            b = payload[i // 8]
            out.append((b >> (i % 8)) & 0x01)
        return out

    def read_words(self, function_code: int, start_addr: int, count: int) -> List[int]:
        pdu = struct.pack('>BHH', function_code, start_addr, count)
        resp = self._send_pdu(pdu)
        if len(resp) < 3:
            raise RuntimeError(f'Invalid response for FC{function_code}: {resp.hex()}')
        if resp[0] == (function_code | 0x80):
            raise RuntimeError(f'Invalid response for FC{function_code}: {resp.hex()}')
        byte_count = resp[1]
        payload = resp[2:2 + byte_count]
        if len(payload) != count * 2:
            raise RuntimeError(f'Unexpected payload length for FC{function_code}: {len(payload)}')
        return list(struct.unpack(f'>{count}H', payload))


def format_change(area: str, base: int, idx: int, old: int, new: int) -> str:
    return f'[{area}] addr={base + idx} ({base + idx + 1} one-based): {old} -> {new}'


def detect_changes(area: str, base: int, old_vals: List[int], new_vals: List[int]) -> List[str]:
    out = []
    limit = min(len(old_vals), len(new_vals))
    for i in range(limit):
        if old_vals[i] != new_vals[i]:
            out.append(format_change(area, base, i, old_vals[i], new_vals[i]))
    return out


def try_read_area(client: ModbusTCPClient, area: str, args, prev_map: Dict[str, List[int]], err_once: Dict[str, bool]) -> Optional[List[str]]:
    try:
        if area == 'FC1_COIL':
            now = client.read_bits(0x01, args.coils_start, args.coils_count)
            lines = detect_changes(area, args.coils_start, prev_map[area], now)
        elif area == 'FC2_DISCRETE':
            now = client.read_bits(0x02, args.discrete_start, args.discrete_count)
            lines = detect_changes(area, args.discrete_start, prev_map[area], now)
        elif area == 'FC3_HOLDING':
            now = client.read_words(0x03, args.holding_start, args.holding_count)
            lines = detect_changes(area, args.holding_start, prev_map[area], now)
        else:
            now = client.read_words(0x04, args.input_start, args.input_count)
            lines = detect_changes(area, args.input_start, prev_map[area], now)

        prev_map[area] = now
        return lines
    except Exception as exc:
        if not err_once.get(area, False):
            print(f'[WARN] {area} read failed, will keep running: {exc}')
            err_once[area] = True
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description='Monitor Modbus points and print changes in real time')
    parser.add_argument('--ip', default='127.0.0.1', help='Controller IP')
    parser.add_argument('--port', type=int, default=500, help='Modbus TCP port')
    parser.add_argument('--unit-id', type=int, default=1, help='Modbus unit id')
    parser.add_argument('--timeout', type=float, default=1.0, help='Socket timeout seconds')
    parser.add_argument('--interval-ms', type=int, default=100, help='Polling interval ms')
    parser.add_argument('--coils-start', type=int, default=0, help='FC1 coils start addr (0-based)')
    parser.add_argument('--coils-count', type=int, default=64, help='FC1 coils count')
    parser.add_argument('--discrete-start', type=int, default=0, help='FC2 discrete inputs start addr (0-based)')
    parser.add_argument('--discrete-count', type=int, default=64, help='FC2 discrete inputs count')
    parser.add_argument('--holding-start', type=int, default=0, help='FC3 holding regs start addr (0-based)')
    parser.add_argument('--holding-count', type=int, default=32, help='FC3 holding regs count')
    parser.add_argument('--input-start', type=int, default=0, help='FC4 input regs start addr (0-based)')
    parser.add_argument('--input-count', type=int, default=32, help='FC4 input regs count')
    parser.add_argument('--no-fc1', action='store_true', help='Disable FC1 (coils)')
    parser.add_argument('--no-fc2', action='store_true', help='Disable FC2 (discrete inputs)')
    parser.add_argument('--no-fc3', action='store_true', help='Disable FC3 (holding regs)')
    parser.add_argument('--no-fc4', action='store_true', help='Disable FC4 (input regs)')
    args = parser.parse_args()

    enabled = {
        'FC1_COIL': not args.no_fc1,
        'FC2_DISCRETE': not args.no_fc2,
        'FC3_HOLDING': not args.no_fc3,
        'FC4_INPUT': not args.no_fc4,
    }

    client = ModbusTCPClient(args.ip, args.port, args.unit_id, args.timeout)
    try:
        print(f'[INFO] Connecting {args.ip}:{args.port}, unit={args.unit_id} ...')
        client.connect()
        print('[INFO] Connected. Start toggling gripper in vendor software now. Press Ctrl+C to stop.')

        prev_map: Dict[str, List[int]] = {}
        err_once: Dict[str, bool] = {}

        for area in enabled:
            if not enabled[area]:
                continue
            lines = try_read_area(client, area, args, prev_map, err_once)
            if lines is None:
                enabled[area] = False

        print('[INFO] Baseline captured.')

        while True:
            out_lines = []
            for area in ['FC1_COIL', 'FC2_DISCRETE', 'FC3_HOLDING', 'FC4_INPUT']:
                if not enabled.get(area, False):
                    continue
                lines = try_read_area(client, area, args, prev_map, err_once)
                if lines:
                    out_lines.extend(lines)

            if out_lines:
                ts = time.strftime('%H:%M:%S')
                for line in out_lines:
                    print(f'[{ts}] {line}')

            time.sleep(max(0.01, args.interval_ms / 1000.0))

    except KeyboardInterrupt:
        print('\n[INFO] Stopped by user.')
        return 0
    except Exception as exc:
        print(f'[ERROR] {exc}')
        return 1
    finally:
        client.close()


if __name__ == '__main__':
    raise SystemExit(main())
