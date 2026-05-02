#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import os
import platform
import re
import time

from gripper_pci464e_control import ZAUXWrapper, load_zaux_dll


def _parse_int(s: str):
    m = re.search(r'-?\d+', s or '')
    return int(m.group(0)) if m else None


def _query_channel(z: ZAUXWrapper, kind: str, ch0: int):
    candidates = [
        f'?{kind}({ch0})',
        f'? {kind}({ch0})',
        f'{kind}({ch0})',
    ]
    for cmd in candidates:
        try:
            resp = z.direct_command(cmd)
            v = _parse_int(resp)
            if v is not None:
                return 1 if v != 0 else 0
        except Exception:
            pass
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description='Monitor PCI/local IO state changes via zaux direct commands')
    ap.add_argument('--dll-dir', default='.', help='Directory containing zauxdll/zmotion dll')
    ap.add_argument('--card-index', type=int, default=0)
    ap.add_argument('--interval-ms', type=int, default=100)
    ap.add_argument('--start', type=int, default=0, help='Start channel (0-based)')
    ap.add_argument('--count', type=int, default=16, help='Channel count')
    ap.add_argument('--monitor-op', action='store_true', default=True)
    ap.add_argument('--monitor-in', action='store_true', default=True)
    args = ap.parse_args()

    try:
        print(f'[INFO] Python={platform.python_version()} arch={platform.architecture()[0]} cwd={os.getcwd()}')
        for name in ('zauxdll64.dll', 'zauxdll.dll', 'zmotion.dll'):
            p = os.path.join(args.dll_dir, name)
            print(f'[INFO] DLL check: {p} exists={os.path.exists(p)}')
        dll = load_zaux_dll(args.dll_dir)
        z = ZAUXWrapper(dll)
        z.connect_pci(args.card_index)
        print(f'[INFO] Connected PCI/local card index={args.card_index}')
        print('[INFO] Toggle gripper in vendor software now. Press Ctrl+C to stop.')

        prev = {}
        while True:
            lines = []
            for ch in range(args.start, args.start + args.count):
                if args.monitor_op:
                    key = ('OP', ch)
                    v = _query_channel(z, 'OP', ch)
                    if v is not None:
                        if key in prev and prev[key] != v:
                            lines.append(f'[OP] ch={ch} ({ch+1} one-based): {prev[key]} -> {v}')
                        prev[key] = v

                if args.monitor_in:
                    key = ('IN', ch)
                    v = _query_channel(z, 'IN', ch)
                    if v is not None:
                        if key in prev and prev[key] != v:
                            lines.append(f'[IN] ch={ch} ({ch+1} one-based): {prev[key]} -> {v}')
                        prev[key] = v

            if lines:
                ts = time.strftime('%H:%M:%S')
                for line in lines:
                    print(f'[{ts}] {line}')

            time.sleep(max(0.01, args.interval_ms / 1000.0))
    except KeyboardInterrupt:
        print('\n[INFO] Stopped by user.')
        return 0
    except Exception as exc:
        print(f'[ERROR] {exc}')
        return 1
    finally:
        try:
            z.disconnect()
        except Exception:
            pass


if __name__ == '__main__':
    raise SystemExit(main())
