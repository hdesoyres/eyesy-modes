#!/usr/bin/env python3
"""Affiche les messages OSC reçus de ZIG SIM sur un port UDP."""

import argparse
from datetime import datetime
import math
import socket
import struct
import sys


OSC_NUMBERS = {"i": ">i", "f": ">f", "h": ">q", "d": ">d"}
OSC_CONSTANTS = {"T": True, "F": False, "N": None, "I": float("inf")}


def read_osc_string(packet, offset):
    end = packet.index(b"\0", offset)
    next_offset = (end + 4) & ~3
    if next_offset > len(packet):
        raise ValueError("chaîne OSC tronquée")
    return packet[offset:end].decode("utf-8"), next_offset


def read_osc_packet(packet, depth=0):
    if packet.startswith(b"#bundle\0"):
        if depth >= 16 or len(packet) < 16:
            raise ValueError("bundle OSC invalide")
        offset = 16  # En-tête et horodatage OSC, ignoré pour l'affichage en direct.
        while offset < len(packet):
            size, = struct.unpack_from(">i", packet, offset)
            offset += 4
            if size <= 0 or size % 4 or offset + size > len(packet):
                raise ValueError("taille de message invalide dans le bundle OSC")
            yield from read_osc_packet(packet[offset:offset + size], depth + 1)
            offset += size
        return

    if not packet.startswith(b"/"):
        raise ValueError("format inattendu, vérifie que ZIG SIM envoie en OSC")

    address, offset = read_osc_string(packet, 0)
    tags, offset = read_osc_string(packet, offset)
    if not tags.startswith(","):
        raise ValueError("liste des types OSC manquante")

    values = []
    for tag in tags[1:]:
        if tag in OSC_NUMBERS:
            fmt = OSC_NUMBERS[tag]
            value, = struct.unpack_from(fmt, packet, offset)
            offset += struct.calcsize(fmt)
        elif tag in ("s", "S"):
            value, offset = read_osc_string(packet, offset)
        elif tag in OSC_CONSTANTS:
            value = OSC_CONSTANTS[tag]
        else:
            raise ValueError(f"type OSC non pris en charge : {tag!r}")
        values.append(value)

    yield address, values


def format_value(value):
    return format(value, ".8g") if isinstance(value, float) else repr(value)


def monitor_terminal(receiver, port):
    print(f"Écoute OSC/UDP sur le port {port}. Ctrl+C pour arrêter.", flush=True)
    while True:
        data, (host, source_port) = receiver.recvfrom(65535)
        timestamp = datetime.now().isoformat(sep=" ", timespec="milliseconds")
        prefix = f"{timestamp}  {host}:{source_port}"
        try:
            for address, values in read_osc_packet(data):
                formatted = "  ".join(map(format_value, values))
                print(f"{prefix}  {address}  {formatted}", flush=True)
        except (ValueError, struct.error) as error:
            print(f"{prefix}  Paquet reçu ({len(data)} octets) : {error}", flush=True)


class Reading:
    """Dernière valeur et bornes numériques observées pour un argument OSC."""

    def __init__(self):
        self.low = self.high = None

    def update(self, value):
        self.value = value
        if type(value) not in (int, float) or not math.isfinite(value):
            self.level = None
            return

        self.low = value if self.low is None else min(self.low, value)
        self.high = value if self.high is None else max(self.high, value)
        span = self.high - self.low
        if span == 0:
            self.level = 50
        elif math.isinf(span):
            self.level = 100 * ((value / 2 - self.low / 2) / (self.high / 2 - self.low / 2))
        else:
            self.level = 100 * ((value - self.low) / span)


def monitor_ui(receiver, port):
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        print("Le mode --ui nécessite Tkinter (python3-tk sur Debian/Ubuntu).", file=sys.stderr)
        return 1

    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Impossible d'ouvrir la fenêtre Tkinter : {error}", file=sys.stderr)
        return 1

    root.title("ZIG SIM · Moniteur OSC")
    root.geometry("780x540")
    root.minsize(420, 260)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    header = ttk.Frame(root, padding=(18, 14))
    header.grid(row=0, column=0, columnspan=2, sticky="ew")
    ttk.Label(header, text="ZIG SIM", font="TkHeadingFont").pack(anchor="w")
    status = tk.StringVar(value=f"UDP {port} · En attente de messages OSC")
    ttk.Label(header, textvariable=status).pack(anchor="w", pady=(5, 0))

    style = ttk.Style(root)
    canvas = tk.Canvas(root, highlightthickness=0, background=style.lookup("TFrame", "background"))
    canvas.grid(row=1, column=0, padx=(18, 0), pady=(0, 14), sticky="nsew")
    scrollbar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scrollbar.grid(row=1, column=1, padx=(4, 12), pady=(0, 14), sticky="ns")
    canvas.configure(yscrollcommand=scrollbar.set)
    channels = ttk.Frame(canvas, padding=(0, 0, 8, 0))
    contents = canvas.create_window(0, 0, window=channels, anchor="nw")
    channels.columnconfigure(0, weight=1)
    channels.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox(contents)))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(contents, width=event.width))
    root.bind("<Button-4>", lambda event: canvas.yview_scroll(-1, "units"))
    root.bind("<Button-5>", lambda event: canvas.yview_scroll(1, "units"))

    def scroll(event):
        units = max(1, abs(event.delta) // 120)
        canvas.yview_scroll(-units if event.delta > 0 else units, "units")

    root.bind("<MouseWheel>", scroll)

    readings = {}
    widgets = {}
    receiver.setblocking(False)

    def poll():
        changed = {}
        last_sender = None
        last_error = None
        # Limite le travail par rafraîchissement pour garder la fenêtre réactive.
        for _ in range(256):
            try:
                data, (host, source_port) = receiver.recvfrom(65535)
            except BlockingIOError:
                break
            except OSError as error:
                status.set(f"Erreur réseau : {error}")
                return

            last_sender = f"{host}:{source_port}"
            try:
                for address, values in read_osc_packet(data):
                    for index, value in enumerate(values, start=1):
                        key = (address, index)
                        if key not in readings:
                            readings[key] = Reading()
                        readings[key].update(value)
                        changed[key] = readings[key]
            except (ValueError, struct.error) as error:
                last_error = str(error)

        for (address, index), reading in changed.items():
            key = (address, index)
            if key not in widgets:
                row = ttk.Frame(channels, padding=(0, 7))
                row.grid(row=len(widgets), column=0, sticky="ew")
                row.columnconfigure(0, weight=1)
                ttk.Label(row, text=f"{address}  [{index}]").grid(row=0, column=0, sticky="w")
                value_label = ttk.Label(row, font="TkFixedFont")
                value_label.grid(row=0, column=1, padx=(10, 0), sticky="e")
                gauge = ttk.Progressbar(row, maximum=100, mode="determinate")
                gauge.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")
                bounds = ttk.Label(row, font="TkSmallCaptionFont")
                bounds.grid(row=2, column=0, columnspan=2, sticky="w")
                widgets[key] = value_label, gauge, bounds

            value_label, gauge, bounds = widgets[key]
            value_label.configure(text=format_value(reading.value))
            if reading.level is None:
                gauge.grid_remove()
                bounds.grid_remove()
            else:
                gauge.configure(value=reading.level)
                bounds.configure(text=f"Min. {format_value(reading.low)}   Max. {format_value(reading.high)}")
                gauge.grid()
                bounds.grid()

        if last_sender:
            detail = last_error or f"{len(readings)} variables"
            status.set(f"UDP {port} · {last_sender} · {detail}")
        root.after(30, poll)

    root.after(0, poll)
    root.mainloop()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="port UDP (défaut : 8000)")
    parser.add_argument("--ui", action="store_true", help="afficher les valeurs dans une fenêtre")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port doit être compris entre 1 et 65535")

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as receiver:
            receiver.bind(("0.0.0.0", args.port))
            if args.ui:
                return monitor_ui(receiver, args.port)
            monitor_terminal(receiver, args.port)
    except KeyboardInterrupt:
        print("\nÉcoute arrêtée.")
    except OSError as error:
        print(f"Erreur réseau sur le port UDP {args.port} : {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
