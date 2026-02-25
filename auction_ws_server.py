

import asyncio
import json
import mysql.connector
from mysql.connector import Error
import logging
import time
import websockets
from websockets import WebSocketServerProtocol
from datetime import datetime, timezone

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
LOG = logging.getLogger("auction-ws")

DB_CONFIG = {
    "host": "localhost",
    "database": "auction_app",
    "user": "root",
    "password": "mysqlpasswordthisis"
}

ROOMS = {}          # room → set(ws)
ROOM_STATE = {}     # room → auction state


# ============================================================================
# DATABASE HELPERS
# ============================================================================

def get_db_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except:
        return None


def load_auction_from_db(auction_id):
    conn = get_db_connection()
    if not conn:
        return None

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT auction_id, title, description, starting_price, current_price,
                   end_date, status, highest_bidder, seller_email
            FROM auctions WHERE auction_id=%s
        """, (auction_id,))
        row = cursor.fetchone()

        if not row:
            return None

        state = {
            "auction_id": row["auction_id"],
            "title": row["title"],
            "description": row["description"],
            "seller": row["seller_email"],
            "starting_price": float(row["starting_price"]),
            "highest": float(row["current_price"]),
            "bidder": row["highest_bidder"] or "—",
            "history": [],
            "status": row["status"],
            "endAt": None
        }

        if row["end_date"]:
            end_dt = row["end_date"]
            if end_dt.tzinfo is None:
                end_dt = end_dt.replace(tzinfo=timezone.utc)
            state["endAt"] = int(end_dt.timestamp() * 1000)

        return state

    finally:
        cursor.close()
        conn.close()


def persist_bid_to_db(auction_id, amount, bidder):
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE auctions 
            SET current_price=%s, highest_bidder=%s
            WHERE auction_id=%s
        """, (amount, bidder, auction_id))
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()


def mark_auction_ended_in_db(auction_id, winner, winning_bid):
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE auctions 
            SET status='ended',
                winner_email=%s,
                winning_bid=%s,
                current_price=%s,
                highest_bidder=%s
            WHERE auction_id=%s
        """, (winner, winning_bid, winning_bid, winner, auction_id))
        conn.commit()
        return True
    finally:
        cursor.close()
        conn.close()


# ============================================================================
# BROADCAST HELPERS
# ============================================================================

def make_envelope(room, payload):
    return {
        "room": room,
        "from": "server",
        "ts": int(time.time() * 1000),
        "payload": payload
    }


async def broadcast(room, payload):
    if room not in ROOMS:
        return

    message = json.dumps(make_envelope(room, payload))
    dead = []

    for ws in ROOMS[room]:
        try:
            await ws.send(message)
        except:
            dead.append(ws)

    for ws in dead:
        ROOMS[room].remove(ws)


# ============================================================================
# WEBSOCKET MESSAGE HANDLER
# ============================================================================

async def handle_message(ws, envelope):
    room = envelope.get("room")
    payload = envelope.get("payload", {})
    msg_type = payload.get("type")

    if room not in ROOMS:
        ROOMS[room] = set()
    ROOMS[room].add(ws)
    ws.room = room

    # ---------------- JOIN -----------------
    if msg_type == "join":
        if room not in ROOM_STATE:
            auction_id = room.replace("auction-", "")
            state = load_auction_from_db(auction_id)
            if state:
                ROOM_STATE[room] = state

        if room in ROOM_STATE:
            await ws.send(json.dumps(make_envelope(room, {
                "type": "state-sync",
                "state": ROOM_STATE[room]
            })))
        return

    # ---------------- START -----------------
    if msg_type == "auction-start":
        auction_id = payload["auction_id"]
        endAt = payload["endAt"]

        state = ROOM_STATE.get(room)
        if not state:
            state = load_auction_from_db(auction_id)
            ROOM_STATE[room] = state

        # IMPORTANT: DO NOT RESET PRICE
        state["status"] = "active"
        state["endAt"] = endAt

        await broadcast(room, {
            "type": "auction-started",
            "endAt": endAt
        })
        return

    # ---------------- BID -----------------
    if msg_type == "bid":
        state = ROOM_STATE.get(room)
        if not state or state["status"] != "active":
            return

        amount = payload["bid"]["amount"]
        who = payload["bid"]["who"]

        if amount <= state["highest"]:
            return

        state["highest"] = amount
        state["bidder"] = who

        auction_id = state["auction_id"]
        persist_bid_to_db(auction_id, amount, who)

        await broadcast(room, payload)
        return

    # ---------------- END -----------------
    if msg_type == "end-now":
        state = ROOM_STATE.get(room)
        if not state:
            return

        state["status"] = "ended"
        winner = state["bidder"]
        amount = state["highest"]

        mark_auction_ended_in_db(state["auction_id"], winner, amount)

        await broadcast(room, {
            "type": "auction-ended",
            "winner": winner,
            "final_bid": amount
        })
        return


# ============================================================================
# TIMER WATCHER
# ============================================================================

async def timer():
    while True:
        await asyncio.sleep(1)
        now = int(time.time() * 1000)

        for room, state in list(ROOM_STATE.items()):
            if state["status"] != "active":
                continue

            if state["endAt"] and now > state["endAt"]:
                state["status"] = "ended"
                winner = state["bidder"]
                amount = state["highest"]
                mark_auction_ended_in_db(state["auction_id"], winner, amount)

                await broadcast(room, {
                    "type": "auction-ended",
                    "winner": winner,
                    "final_bid": amount
                })


# ============================================================================
# WEBSOCKET HANDLER
# ============================================================================

async def websocket_handler(ws: WebSocketServerProtocol):
    try:
        async for msg in ws:
            try:
                envelope = json.loads(msg)
                await handle_message(ws, envelope)
            except:
                LOG.exception("Invalid WS message")
    except Exception as e:
        LOG.error(f"WS handler error: {e}")
    finally:
        if hasattr(ws, "room"):
            if ws.room in ROOMS:
                ROOMS[ws.room].discard(ws)


# ============================================================================
# MAIN
# ============================================================================

async def main():
    asyncio.create_task(timer())
    async with websockets.serve(websocket_handler, "0.0.0.0", 8080):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
