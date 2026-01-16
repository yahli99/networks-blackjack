# server.py
import socket
import threading
import time
import random
import struct
from protocol import (
    pack_offer, UDP_LISTEN_PORT, unpack_request, REQUEST_FMT,
    PAYLOAD_DECISION_FMT, PAYLOAD_SERVER_FMT,
    unpack_decision, pack_server_payload,
    RES_NOT_OVER, RES_WIN, RES_LOSS, RES_TIE, card_value
)

TEAM_NAME = "Camels"


def recv_exact(conn: socket.socket, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = conn.recv(n - len(data))
        if not chunk:
            raise ConnectionError("connection closed while receiving")
        data += chunk
    return data


def offer_loop(tcp_port: int):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    msg = pack_offer(tcp_port, TEAM_NAME)
    while True:
        s.sendto(msg, ("<broadcast>", UDP_LISTEN_PORT))
        time.sleep(1)


def new_deck():
    # ranks 1..13, suits 0..3
    deck = [(r, s) for s in range(4) for r in range(1, 14)]
    random.shuffle(deck)
    return deck


def send_card(conn, result, card):
    rank, suit = card
    conn.sendall(pack_server_payload(result, rank, suit))


def play_one_round(conn):
    deck = new_deck()

    player = [deck.pop(), deck.pop()]
    dealer = [deck.pop(), deck.pop()]  # dealer[1] is hidden initially

    # Send: player 2 cards + dealer upcard (all NOT_OVER)
    send_card(conn, RES_NOT_OVER, player[0])
    send_card(conn, RES_NOT_OVER, player[1])
    send_card(conn, RES_NOT_OVER, dealer[0])

    player_sum = sum(card_value(r) for r, _ in player)
    dealer_sum = sum(card_value(r) for r, _ in dealer)

    # Player turn
    while True:
        if player_sum > 21:
            send_card(conn, RES_LOSS, player[-1])
            return RES_LOSS

        # Timeout ONLY while waiting for the player's decision
        conn.settimeout(120)
        try:
            raw = recv_exact(conn, struct.calcsize(PAYLOAD_DECISION_FMT))
            decision = unpack_decision(raw)
        except socket.timeout:
            decision = "Stand"
        finally:
            conn.settimeout(None)

        if decision == "Hittt":
            c = deck.pop()
            player.append(c)
            player_sum += card_value(c[0])

            if player_sum > 21:
                send_card(conn, RES_LOSS, c)
                return RES_LOSS
            else:
                send_card(conn, RES_NOT_OVER, c)
                continue

        # Stand
        break

    # Dealer turn
    # If dealer already stands (>=17) with the hidden card, send ONLY ONCE with final result
    if dealer_sum >= 17:
        final_card = dealer[1]  # reveal hidden card only once, with final res
    else:
        # reveal hidden card (NOT_OVER)
        send_card(conn, RES_NOT_OVER, dealer[1])

        final_card = None
        while dealer_sum < 17:
            c = deck.pop()
            dealer.append(c)
            dealer_sum += card_value(c[0])

            if dealer_sum > 21:
                # bust card sent ONCE with final WIN
                send_card(conn, RES_WIN, c)
                return RES_WIN

            if dealer_sum < 17:
                # intermediate dealer cards
                send_card(conn, RES_NOT_OVER, c)
            else:
                # this is the LAST dealer card -> send it only once with final result
                final_card = c
                break

        if final_card is None:
            # should not really happen, but safe fallback
            final_card = dealer[-1]

    # Compare totals (dealer_sum <= 21 here)
    if player_sum > dealer_sum:
        send_card(conn, RES_WIN, final_card)
        return RES_WIN
    if dealer_sum > player_sum:
        send_card(conn, RES_LOSS, final_card)
        return RES_LOSS

    send_card(conn, RES_TIE, final_card)
    return RES_TIE




def handle_client(conn: socket.socket, addr):
    try:
        conn.settimeout(120)

        req_len = struct.calcsize(REQUEST_FMT)
        raw = recv_exact(conn, req_len)
        rounds, client_name = unpack_request(raw)
        print(f"TCP client {addr} requested {rounds} rounds. team={client_name}", flush=True)

        for i in range(1, rounds + 1):
            print(f"[{addr}] Round {i}/{rounds} start", flush=True)
            play_one_round(conn)
    except Exception as e:
        print(f"Error with client {addr}: {e}", flush=True)
    finally:
        conn.close()


def main():
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp.bind(("", 0))
    tcp.listen()
    tcp_port = tcp.getsockname()[1]

    print(f"Server started, offering TCP port {tcp_port}", flush=True)

    threading.Thread(target=offer_loop, args=(tcp_port,), daemon=True).start()

    while True:
        conn, addr = tcp.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()
