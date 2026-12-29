"""One controller-origin, nonrecursive IN A question. No resolver or fallback."""
from dataclasses import dataclass
import ipaddress
from pathlib import Path
import socket
import struct
import time

from scripts import health_evidence as store
from scripts.health_snapshot import require

HOST = "edge01"
NAME = b"\x06edge01\x04home\x04arpa\x00"
QUESTION = NAME + struct.pack("!HH", 1, 1)
PORT = 53
TIMEOUT = 3
INVENTORY = Path(__file__).resolve().parents[1]/"ansible/inventory"


def endpoint():
    groups = store.load_mapping(INVENTORY/"hosts.yml")["all"]["children"]
    matches = [g["hosts"][HOST] for g in groups.values() if g.get("hosts", {}).get(HOST)]
    require(len(matches) == 1 and set(matches[0]) == {"ansible_host", "ansible_user"})
    address = matches[0]["ansible_host"]
    require(type(address) is str and
            address == store.load_mapping(INVENTORY/"host_vars/edge01.yml")["primary_ip"])
    ip = ipaddress.IPv4Address(address)
    require(ip.is_private and not (ip.is_loopback or ip.is_link_local or ip.is_unspecified
                                  or ip.is_reserved or ip.is_multicast))
    return address, PORT


def binding(scope):
    require(list(scope) == [HOST] and scope[HOST]["id"] == store.EDGE)
    return b"dns\0" + QUESTION + socket.inet_aton(endpoint()[0]) + struct.pack("!H", PORT)


@dataclass(frozen=True)
class Exchange:
    """Ephemeral only. Neither packet nor endpoint is serialized."""
    run: str
    identifier: int
    peer: tuple
    packet: bytes
    received: int
    elapsed: float
    timeout: bool = False


def transaction(token):
    # The first sixteen random bits of the caller's independently issued UUID4.
    return int(token.run[:4], 16)


def probe(token, approved_address):
    require(token.check == store.DNS and token.expected == (store.EDGE,))
    peer = endpoint()
    require(peer == (approved_address, PORT))
    identifier = transaction(token)
    request = struct.pack("!6H", identifier, 0, 1, 0, 0, 0) + QUESTION
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(TIMEOUT)
        sock.connect(peer)
        start = time.monotonic()
        require(sock.send(request) == len(request))
        left = TIMEOUT - (time.monotonic() - start)
        require(left > 0)
        sock.settimeout(left)
        try:
            packet, sender = sock.recvfrom(513)
        except (socket.timeout, ConnectionRefusedError):
            return Exchange(token.run, identifier, peer, b"", store.now_ms(), time.monotonic()-start, True)
        return Exchange(token.run, identifier, sender, packet, store.now_ms(), time.monotonic()-start)


def project(exchange, token):
    """Accept only the narrow single-answer wire shape for this fixed record."""
    require(isinstance(exchange, Exchange) and exchange.run == token.run)
    require(token.check == store.DNS and token.expected == (store.EDGE,))
    require(exchange.identifier == transaction(token))
    require(exchange.peer == endpoint() and exchange.elapsed >= 0)
    received = exchange.received
    if exchange.timeout or exchange.elapsed > TIMEOUT:
        return dict(status="unreachable", received=received)
    packet = exchange.packet
    offset = 12 + len(QUESTION)
    require(offset <= len(packet) <= 512)
    identifier, flags, questions, answers, authority, extra = struct.unpack("!6H", packet[:12])
    require(identifier == exchange.identifier and questions == 1 and packet[12:offset].lower() == QUESTION)
    require(flags & 0x8000 and not flags & 0x7840)  # response, standard opcode, reserved bit clear
    # A missing owner, dangling pointer or truncated RR is not a measurement.
    if answers == 1 and not authority and not extra:
        require(len(packet) >= offset + 11)
    if answers == authority == extra == 0:
        require(len(packet) == offset)
    value = "failed"
    if flags & 0x0400 and not flags & 0x020f and (answers, authority, extra) == (1, 0, 0):
        # The only earlier full owner is the question at byte 12.
        answer = packet[offset:]
        if answer.startswith(b"\xc0\x0c"):
            answer = answer[2:]
        elif answer.lower().startswith(NAME):
            answer = answer[len(NAME):]
        else:
            # Do not treat a different or malformed owner as a matching answer.
            raise ValueError("Unexpected DNS owner")
        require(len(answer) >= 10)
        kind, cls, _, length = struct.unpack("!HHIH", answer[:10])
        require(len(answer) == 10 + length)
        if kind == cls == 1 and length == 4 and answer[10:] == socket.inet_aton(exchange.peer[0]):
            value = "healthy"
    return dict(status="observed", value=value, at=received, received=received)
