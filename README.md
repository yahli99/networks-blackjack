# Intro to Computer Networks – Blackjack Hackathon

A simple UDP+TCP client/server implementation for the course hackathon.
The server broadcasts UDP offers, clients connect over TCP, and the game is played for a fixed number of rounds.

## Project Structure
- `server.py` – UDP offer broadcaster + TCP server + game logic
- `client.py` – UDP offer listener + TCP client + interactive UI (Hit/Stand)
- `protocol.py` – message formats (pack/unpack) and shared constants
- `main.py` – optional / unused

## Requirements
- Python 3.10+ (recommended)
- Works on Windows (PowerShell) and should be cross-platform

## Setup (Windows / PowerShell)
Create and activate a virtual environment:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1

Run

Start the server (Terminal 1):

python server.py


Start the client (Terminal 2):

python client.py


The client will ask for the number of rounds and then prompt for Hit / Stand.

Notes

UDP offers are broadcast once per second.

The client listens on UDP port 13122 (per the spec).

Timeouts are enforced on the server side per decision (if no input is received in time, the server treats it as Stand).