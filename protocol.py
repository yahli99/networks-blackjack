# protocol.py
import struct

MAGIC_COOKIE = 0xabcddcba

TYPE_OFFER   = 0x2
TYPE_REQUEST = 0x3
TYPE_PAYLOAD = 0x4

RES_NOT_OVER = 0x0
RES_TIE      = 0x1
RES_LOSS     = 0x2
RES_WIN      = 0x3

UDP_LISTEN_PORT = 13122

OFFER_FMT   = "!IBH32s"
REQUEST_FMT = "!IBB32s"

PAYLOAD_DECISION_FMT = "!IB5s"    # cookie, type, "Hittt"/"Stand"
PAYLOAD_SERVER_FMT   = "!IBBHB"   # cookie, type, result, rank(u16), suit(u8)

SUITS = ["H", "D", "C", "S"]  # 0-3 (HDCS)


def _fix_name(name: str) -> bytes:
    b = name.encode("utf-8", errors="ignore")
    return b[:32].ljust(32, b"\x00")


def pack_offer(tcp_port: int, server_name: str) -> bytes:
    return struct.pack(OFFER_FMT, MAGIC_COOKIE, TYPE_OFFER, tcp_port, _fix_name(server_name))


def unpack_offer(data: bytes) -> tuple[int, str]:
    if len(data) != struct.calcsize(OFFER_FMT):
        raise ValueError("bad offer length")
    cookie, mtype, port, raw = struct.unpack(OFFER_FMT, data)
    if cookie != MAGIC_COOKIE or mtype != TYPE_OFFER:
        raise ValueError("bad offer header")
    name = raw.split(b"\x00", 1)[0].decode("utf-8", errors="ignore")
    return port, name


def pack_request(rounds: int, client_name: str) -> bytes:
    if not (1 <= rounds <= 255):
        raise ValueError("rounds must be 1..255")
    return struct.pack(REQUEST_FMT, MAGIC_COOKIE, TYPE_REQUEST, rounds, _fix_name(client_name))


def unpack_request(data: bytes) -> tuple[int, str]:
    if len(data) != struct.calcsize(REQUEST_FMT):
        raise ValueError("bad request length")
    cookie, mtype, rounds, raw = struct.unpack(REQUEST_FMT, data)
    if cookie != MAGIC_COOKIE or mtype != TYPE_REQUEST:
        raise ValueError("bad request header")
    name = raw.split(b"\x00", 1)[0].decode("utf-8", errors="ignore")
    return rounds, name


def pack_decision(decision: str) -> bytes:
    # must be exactly "Hittt" or "Stand" (5 bytes)
    if decision not in ("Hittt", "Stand"):
        raise ValueError("decision must be Hittt or Stand")
    return struct.pack(PAYLOAD_DECISION_FMT, MAGIC_COOKIE, TYPE_PAYLOAD, decision.encode("ascii"))


def unpack_decision(data: bytes) -> str:
    if len(data) != struct.calcsize(PAYLOAD_DECISION_FMT):
        raise ValueError("bad decision length")
    cookie, mtype, raw = struct.unpack(PAYLOAD_DECISION_FMT, data)
    if cookie != MAGIC_COOKIE or mtype != TYPE_PAYLOAD:
        raise ValueError("bad decision header")
    d = raw.decode("ascii", errors="ignore")
    if d not in ("Hittt", "Stand"):
        raise ValueError("bad decision value")
    return d


def pack_server_payload(result: int, rank: int, suit: int) -> bytes:
    # rank encoded 01-13 (u16), suit 0-3 (HDCS)
    if not (1 <= rank <= 13):
        raise ValueError("rank must be 1..13")
    if not (0 <= suit <= 3):
        raise ValueError("suit must be 0..3")
    return struct.pack(PAYLOAD_SERVER_FMT, MAGIC_COOKIE, TYPE_PAYLOAD, result, rank, suit)


def unpack_server_payload(data: bytes) -> tuple[int, int, int]:
    if len(data) != struct.calcsize(PAYLOAD_SERVER_FMT):
        raise ValueError("bad server payload length")
    cookie, mtype, result, rank, suit = struct.unpack(PAYLOAD_SERVER_FMT, data)
    if cookie != MAGIC_COOKIE or mtype != TYPE_PAYLOAD:
        raise ValueError("bad server payload header")
    return result, rank, suit


def card_value(rank: int) -> int:
    # 1=Ace(11), 2-10 as is, 11-13 (JQK) = 10
    if rank == 1:
        return 11
    if 2 <= rank <= 10:
        return rank
    return 10
