# -*- coding: utf-8 -*-
"""Decode OSC messages and bundles in Python 2.7 and 3."""

import struct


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
            for message in read_osc_packet(packet[offset:offset + size], depth + 1):
                yield message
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
            raise ValueError("type OSC non pris en charge : {!r}".format(tag))
        values.append(value)

    yield address, values
