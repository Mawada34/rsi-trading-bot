import websocket
import json
import numpy as np
from collections import deque

# CONFIG
API_TOKEN =() # Replace with your actual Deriv API token
symbol = "R_100"
stake = 1
duration = 1
rsi_period = 14

prices = deque(maxlen=rsi_period + 1)
authorized = False


# RSI CALCULATION
def calculate_rsi(prices):
    if len(prices) < rsi_period + 1:
        return None

    deltas = np.diff(prices)
    gains = deltas[deltas > 0].sum() / rsi_period
    losses = -deltas[deltas < 0].sum() / rsi_period

    if losses == 0:
        return 100

    rs = gains / losses
    return 100 - (100 / (1 + rs))


# WEBSOCKET HANDLERS
def on_open(ws):
    print("Connection opened")
    ws.send(json.dumps({"authorize": API_TOKEN}))


def on_message(ws, message):
    global authorized
    data = json.loads(message)
    msg_type = data.get("msg_type")

    if msg_type == "authorize":
        print("Authorized!")
        authorized = True
        ws.send(json.dumps({"ticks_subscribe": symbol}))

    elif msg_type == "tick":
        price = float(data["tick"]["quote"])
        prices.append(price)

        rsi = calculate_rsi(list(prices))
        print(f"Latest price: {price}, RSI: {rsi}")

        if rsi is None:
            return

        # Decision logic
        if rsi < 30:
            place_trade(ws, "CALL")
        elif rsi > 70:
            place_trade(ws, "PUT")


def place_trade(ws, contract_type):
    print(f"Placing trade: {contract_type}")
    trade = {
        "buy": 1,
        "price": stake,
        "parameters": {
            "amount": stake,
            "basis": "stake",
            "contract_type": contract_type,
            "currency": "USD",
            "duration": duration,
            "duration_unit": "t",
            "symbol": symbol
        }
    }
    ws.send(json.dumps(trade))


def on_error(ws, error):
    print("Error:", error)


def on_close(ws, close_status_code, close_msg):
    print("Connection closed:", close_status_code, close_msg)


if __name__ == "__main__":
    ws_url = "wss://ws.deriv.com/websockets/v3"
    ws = websocket.WebSocketApp(
        ws_url,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    ws.run_forever()
