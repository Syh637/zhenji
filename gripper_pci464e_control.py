#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import ctypes
import os
import platform
import time


def load_zaux_dll(dll_dir: str) -> ctypes.CDLL:
    systype = platform.system()
    arch64 = platform.architecture()[0] == "64bit"

    if systype != "Windows":
        raise RuntimeError(f"当前系统为 {systype}，该脚本用于 Windows + zauxdll")

    candidates = []
    if arch64:
        candidates = ["zauxdll64.dll", "zauxdll.dll"]
    else:
        candidates = ["zauxdll.dll", "zauxdll64.dll"]

    dll_path = None
    for name in candidates:
        p = os.path.join(dll_dir, name)
        if os.path.exists(p):
            dll_path = p
            break
    if not dll_path:
        raise FileNotFoundError(f"未找到动态库: {os.path.join(dll_dir, candidates[0])}")

    dll_dir = os.path.abspath(dll_dir)
    if hasattr(os, "add_dll_directory"):
        os.add_dll_directory(dll_dir)

    # Preload common dependency beside zauxdll so network-share launches work on modern Windows.
    dep_path = os.path.join(dll_dir, "zmotion.dll")
    if os.path.exists(dep_path):
        try:
            ctypes.WinDLL(dep_path)
        except OSError:
            # Some hosts cannot preload from network/temp paths due to missing VC runtimes;
            # continue and let zauxdll load decide.
            pass

    zauxdll = ctypes.WinDLL(dll_path)

    # Optional type hints for safer call (when symbol exists)
    if hasattr(zauxdll, "ZAux_OpenEth"):
        zauxdll.ZAux_OpenEth.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
        zauxdll.ZAux_OpenEth.restype = ctypes.c_int
    if hasattr(zauxdll, "ZAux_Close"):
        zauxdll.ZAux_Close.argtypes = [ctypes.c_void_p]
        zauxdll.ZAux_Close.restype = ctypes.c_int
    if hasattr(zauxdll, "ZAux_DirectCommand"):
        zauxdll.ZAux_DirectCommand.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        zauxdll.ZAux_DirectCommand.restype = ctypes.c_int

    return zauxdll


class ZAUXWrapper:
    def __init__(self, dll: ctypes.CDLL):
        self.dll = dll
        self.handle = ctypes.c_void_p()
        self.is_connected = False
        self.sys_ip = ""

    def connect_eth(self, ip: str) -> None:
        if self.is_connected:
            self.disconnect()
        if not hasattr(self.dll, "ZAux_OpenEth"):
            raise RuntimeError("当前 zauxdll 不包含 ZAux_OpenEth")
        ret = self.dll.ZAux_OpenEth(ip.encode("utf-8"), ctypes.byref(self.handle))
        if ret != 0 or not self.handle.value:
            raise RuntimeError(f"连接控制卡失败: ip={ip}, ret={ret}")

        self.is_connected = True
        self.sys_ip = ip

    def connect_pci(self, card_index: int = 0) -> None:
        if self.is_connected:
            self.disconnect()
        if not hasattr(self.dll, "ZAux_OpenPci"):
            raise RuntimeError("当前 zauxdll 不包含 ZAux_OpenPci，无法本机PCI直连")

        open_pci = self.dll.ZAux_OpenPci
        # Try common signatures:
        # 1) ZAux_OpenPci(card_index, &handle)
        # 2) ZAux_OpenPci(&handle)
        tried = []
        try:
            open_pci.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
            open_pci.restype = ctypes.c_int
            ret = open_pci(int(card_index), ctypes.byref(self.handle))
            tried.append(("ZAux_OpenPci(int,handle)", ret))
            if ret == 0 and self.handle.value:
                self.is_connected = True
                self.sys_ip = f"PCI:{card_index}"
                return
        except Exception as exc:
            tried.append(("ZAux_OpenPci(int,handle)", f"exception:{exc}"))

        try:
            open_pci.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
            open_pci.restype = ctypes.c_int
            ret = open_pci(ctypes.byref(self.handle))
            tried.append(("ZAux_OpenPci(handle)", ret))
            if ret == 0 and self.handle.value:
                self.is_connected = True
                self.sys_ip = "PCI"
                return
        except Exception as exc:
            tried.append(("ZAux_OpenPci(handle)", f"exception:{exc}"))

        raise RuntimeError(f"本机PCI连接失败: tried={tried}")

    def disconnect(self) -> None:
        if self.handle.value:
            try:
                if hasattr(self.dll, "ZAux_Close"):
                    self.dll.ZAux_Close(self.handle)
            finally:
                self.handle = ctypes.c_void_p()
                self.is_connected = False

    def direct_command(self, cmd: str) -> str:
        if not self.is_connected or not self.handle.value:
            raise RuntimeError("控制卡未连接")
        if not hasattr(self.dll, "ZAux_DirectCommand"):
            raise RuntimeError("当前 zauxdll 不包含 ZAux_DirectCommand")
        cmdbuffer = (ctypes.c_char * 2048)()
        ret = self.dll.ZAux_DirectCommand(
            self.handle,
            cmd.encode("utf-8"),
            cmdbuffer,
            2048,
        )
        msg = bytes(cmdbuffer).split(b"\x00", 1)[0].decode(errors="ignore").strip()
        if ret != 0:
            raise RuntimeError(f"指令执行失败: cmd={cmd}, ret={ret}, msg={msg}")
        return msg


class GripperPCI464E:
    def __init__(self, zaux: ZAUXWrapper, one_based_io: bool = True):
        self.zaux = zaux
        self.one_based_io = one_based_io

    def _norm_ch(self, ch: int) -> int:
        if ch < 0:
            raise ValueError("输出口编号不能为负数")
        if self.one_based_io:
            if ch < 1:
                raise ValueError("1-based 输出口编号必须 >= 1")
            return ch - 1
        return ch

    def set_output(self, ch: int, val: int) -> None:
        ch0 = self._norm_ch(ch)
        v = 1 if int(val) else 0
        # PCI464E BASIC OP 指令：OP(口号)=值
        self.zaux.direct_command(f"OP({ch0})={v}")

    def open_gripper(self, io_open: int, io_close: int, pulse_ms: int = 80, keep_open_high: bool = True) -> None:
        # 先拉低夹紧
        self.set_output(io_close, 0)
        # 拉高张开
        self.set_output(io_open, 1)

        if pulse_ms > 0:
            time.sleep(pulse_ms / 1000.0)

        # 线圈保护：可选择保持高电平或回零
        if not keep_open_high:
            self.set_output(io_open, 0)

    def close_gripper(self, io_open: int, io_close: int, pulse_ms: int = 80, keep_close_high: bool = True) -> None:
        self.set_output(io_open, 0)
        self.set_output(io_close, 1)

        if pulse_ms > 0:
            time.sleep(pulse_ms / 1000.0)

        if not keep_close_high:
            self.set_output(io_close, 0)


def main() -> int:
    parser = argparse.ArgumentParser(description="PCI464E gripper IO control via zauxdll")
    parser.add_argument("--mode", choices=["auto", "pci", "eth"], default="pci", help="连接模式，默认pci")
    parser.add_argument("--ip", default="", help="ETH模式下控制卡IP")
    parser.add_argument("--card-index", type=int, default=0, help="PCI模式下卡号，默认0")
    parser.add_argument("--dll-dir", default=os.path.dirname(os.path.abspath(__file__)), help="zauxdll 所在目录")
    parser.add_argument("--io-open", type=int, default=1, help="开夹爪输出口，默认 1（1-based）")
    parser.add_argument("--io-close", type=int, default=3, help="关夹爪输出口，默认 3（1-based）")
    parser.add_argument("--pulse-ms", type=int, default=80, help="输出脉冲毫秒")
    parser.add_argument("--one-based-io", action="store_true", default=True, help="输出口编号按 1-based 解释")
    parser.add_argument("--zero-based-io", dest="one_based_io", action="store_false", help="输出口编号按 0-based 解释")
    parser.add_argument("--release-after-pulse", action="store_true", help="脉冲后将当前动作输出口回零")
    parser.add_argument("--action", choices=["open", "close", "set"], default="open", help="动作")
    parser.add_argument("--set-io", type=int, default=1, help="action=set 时的输出口")
    parser.add_argument("--set-val", type=int, choices=[0, 1], default=1, help="action=set 时的值")
    args = parser.parse_args()

    try:
        dll = load_zaux_dll(args.dll_dir)
        zaux = ZAUXWrapper(dll)
        if args.mode == "pci":
            zaux.connect_pci(args.card_index)
            print(f"[INFO] 已连接控制卡: PCI index={args.card_index}")
        elif args.mode == "eth":
            if not args.ip:
                raise RuntimeError("ETH模式需要 --ip")
            zaux.connect_eth(args.ip)
            print(f"[INFO] 已连接控制卡: {args.ip}")
        else:
            # auto: try PCI first, then ETH
            try:
                zaux.connect_pci(args.card_index)
                print(f"[INFO] 已连接控制卡: PCI index={args.card_index}")
            except Exception as pci_exc:
                if not args.ip:
                    raise RuntimeError(f"auto模式PCI失败且未提供IP: {pci_exc}")
                zaux.connect_eth(args.ip)
                print(f"[INFO] auto模式回退ETH成功: {args.ip}")

        gripper = GripperPCI464E(zaux, one_based_io=args.one_based_io)

        if args.action == "open":
            gripper.open_gripper(
                io_open=args.io_open,
                io_close=args.io_close,
                pulse_ms=args.pulse_ms,
                keep_open_high=not args.release_after_pulse,
            )
            print(f"[OK] 夹爪打开完成: open=IO{args.io_open}, close=IO{args.io_close}")
        elif args.action == "close":
            gripper.close_gripper(
                io_open=args.io_open,
                io_close=args.io_close,
                pulse_ms=args.pulse_ms,
                keep_close_high=not args.release_after_pulse,
            )
            print(f"[OK] 夹爪闭合完成: open=IO{args.io_open}, close=IO{args.io_close}")
        else:
            gripper.set_output(args.set_io, args.set_val)
            print(f"[OK] 设置输出完成: IO{args.set_io}={args.set_val}")

        zaux.disconnect()
        return 0

    except Exception as exc:
        print(f"[ERROR] {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
