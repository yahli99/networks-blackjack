# client.py
import socket
import struct
from protocol import (
    UDP_LISTEN_PORT, unpack_offer, pack_request,
    PAYLOAD_SERVER_FMT, unpack_server_payload,
    pack_decision, RES_NOT_OVER, RES_WIN, RES_LOSS, RES_TIE, SUITS
)

TEAM_NAME = "MyClientTeam"


def recv_exact(conn: socket.socket, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = conn.recv(n - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data += chunk
    return data


def pretty_card(rank: int, suit: int) -> str:
    rank_str = {1:"A", 11:"J", 12:"Q", 13:"K"}.get(rank, str(rank))
    return f"{rank_str}{SUITS[suit]}"


def read_server_msg(tcp: socket.socket):
    raw = recv_exact(tcp, struct.calcsize(PAYLOAD_SERVER_FMT))
    return unpack_server_payload(raw)  # (result, rank, suit)


def main():

    rounds = int(input("How many rounds? (1-255): ").strip())
    if not (1 <= rounds <= 255):
        print("Invalid rounds.")
        return

    # UDP listen
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SO_REUSEPORT"):
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    s.bind(("", UDP_LISTEN_PORT))

    print("Client started, listening for offer requests...")

    while True:
        data, (ip, _) = s.recvfrom(1024)
        try:
            tcp_port, server_name = unpack_offer(data)
        except ValueError:
            continue

        print(f"Received offer from {ip} ({server_name}), tcp_port={tcp_port}")

        try:
            with socket.create_connection((ip, tcp_port), timeout=5) as tcp:
                tcp.settimeout(None)  # no global timeout on the TCP socket

                # reset stats for THIS game/session
                wins = 0
                played = 0

                tcp.sendall(pack_request(rounds, TEAM_NAME))

                # play N rounds on this TCP connection
                for i in range(1, rounds + 1):
                    print(f"\n=== Round {i}/{rounds} ===")
                    played += 1

                    # initial 3 messages: player 2 cards + dealer upcard
                    for _ in range(3):
                        res, r, su = read_server_msg(tcp)
                        if _ < 2:
                            print(f"client Card: {pretty_card(r, su)} (res={res})")
                        else:
                            print(f"dealer card: {pretty_card(r, su)} (res={res})")

                    # decision loop
                    while True:
                        choice = input("Hit or Stand? ").strip().lower()
                        if choice in ("hit", "h"):
                            tcp.sendall(pack_decision("Hittt"))
                        elif choice in ("stand", "s"):
                            tcp.sendall(pack_decision("Stand"))
                        else:
                            print("Type Hit or Stand.")
                            continue

                        # After each decision, server may send 1+ messages until final result
                        while True:
                            res, r, su = read_server_msg(tcp)
                            print(f"client card: {pretty_card(r, su)} (res={res})")

                            if res == RES_NOT_OVER:
                                # if we hit, usually we return to ask again; if we stood, dealer may keep sending
                                # we can't know which case, but we can break to ask user again only after Hit response.
                                # Simple rule: if user chose Hit, break after first NOT_OVER card.
                                if choice in ("hit", "h"):
                                    break
                                else:
                                    continue

                            # final
                            if res == RES_WIN:
                                wins += 1
                                print("Result: WIN")
                            elif res == RES_LOSS:
                                print("Result: LOSS")
                            else:
                                print("Result: TIE")
                            break

                        if res != RES_NOT_OVER:
                            break

                win_rate = wins / played if played else 0.0
                print(f"\nFinished playing {played} rounds, win rate: {win_rate:.2f}")

                s.close()
                return

        except Exception as e:
            print(f"TCP failed: {e}")

        # back to listening forever
        print("\nBack to listening for offers...\n")


if __name__ == "__main__":
    main()