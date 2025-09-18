import socket
import threading
import pickle
import joblib
import os
from datetime import datetime
from langdetect import detect
import numpy as np
import xgboost as xgb

from sklearn.linear_model import LogisticRegression

MODEL_PATH = "LinearSVC.pkl"
TFIDF_VECTOR_PATH = "tfidf_vectorizer.pkl"

try:
    with open(MODEL_PATH, "rb") as f:
        classifier = pickle.load(f)
    print("✅ LinearSVC Model loaded successfully!")
except Exception as e:
    print(f"⚠️ Error loading LinearSVC Model: {e}")
    exit()

try:
    with open(TFIDF_VECTOR_PATH, "rb") as f:
        tfidf_vectorizer = pickle.load(f)
    print("✅ TF-IDF Vectorizer loaded successfully!")
except Exception as e:
    print(f"⚠️ Error loading TF-IDF Vectorizer: {e}")
    exit()

import joblib

MARATHI_MODEL_PATH = "marathi_model.pkl"
MARATHI_TFIDF_PATH = "marathi_vectorizer.pkl"

try:
    marathi_model = joblib.load(MARATHI_MODEL_PATH)
    print("✅ Marathi Stacked Model loaded successfully!")
except Exception as e:
    print(f"⚠️ Error loading Marathi Stacked Model: {e}")
    exit()

try:
    marathi_vectorizer = joblib.load(MARATHI_TFIDF_PATH)
    print("✅ Marathi TF-IDF Vectorizer loaded successfully!")
except Exception as e:
    print(f"⚠️ Error loading Marathi TF-IDF Vectorizer: {e}")
    exit()


HOST = "127.0.0.1"
PORT = 12346

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

def bind_server():
    global PORT
    try:
        server.bind((HOST, PORT))
        print(f"✅ Server bound to {HOST}:{PORT}")
    except OSError as e:
        print(f"⚠️ Port {PORT} in use: {e}")
        PORT += 1
        if PORT > 65535:
            print("❌ No available ports in range!")
            exit()
        print(f"Trying port {PORT}...")
        bind_server()

rooms = {}
lock = threading.Lock()


def detect_cyberbullying(message):
    try:
        lang = detect(message)  # Detect language

        if lang == 'mr':  # Marathi
            # Vectorize input
            vectorized_text = marathi_vectorizer.transform([message])

            # ✅ Load XGBoost Model from JSON
            xgb_model = xgb.XGBClassifier()
            xgb_model.load_model("xgboost_model.json")

            # Load Other Models
            sgd_model = joblib.load("sgd_classifier.pkl")
            rf_model = joblib.load("random_forest.pkl")

            # Extract Meta Features
            xgb_prob = xgb_model.predict_proba(vectorized_text)[:, 1]
            sgd_prob = sgd_model.predict_proba(vectorized_text)[:, 1]
            rf_prob = rf_model.predict_proba(vectorized_text)[:, 1]

            # Combine Features for Meta Model
            stacked_features = np.column_stack([xgb_prob, sgd_prob, rf_prob])

            # Load Meta Model
            meta_model = joblib.load("marathi_model.pkl")

            # Make Prediction
            prediction = meta_model.predict(stacked_features)[0]

        else:  # English/Hinglish
            vectorized_text = tfidf_vectorizer.transform([message])
            prediction = classifier.predict(vectorized_text)[0]

        return prediction
    except Exception as e:
        print(f"⚠️ Error in cyberbullying detection: {e}")
        return 0



def broadcast_message(room_id, sender_id, message, is_offensive=False):
    with lock:
        if room_id not in rooms:
            print(f"⚠️ Room {room_id} not found")
            return
        timestamp = datetime.now().strftime("%H:%M:%S")
        for user_id, client in list(rooms[room_id].items()):
            if user_id != sender_id:
                try:
                    if is_offensive:
                        client.send(f"[{timestamp}] 🚨 {sender_id}: [Message blocked]".encode())
                    else:
                        client.send(f"[{timestamp}] {sender_id}: {message}".encode())
                except:
                    print(f"⚠️ Failed to send to {user_id}")
                    client.close()
                    del rooms[room_id][user_id]


def handle_client(client, addr):
    print(f"🔗 New connection from {addr}")
    try:
        user_id = client.recv(1024).decode("utf-8").strip()
        room_id = client.recv(1024).decode("utf-8").strip()

        if not user_id or not room_id:
            client.send("❌ Invalid user or room ID".encode())
            client.close()
            return

        with lock:
            if room_id not in rooms:
                rooms[room_id] = {}
            if user_id in rooms[room_id]:
                client.send("❌ User ID already taken in this room".encode())
                client.close()
                return
            rooms[room_id][user_id] = client

        print(f"📩 {user_id} joined room {room_id}")
        client.send(f"✅ Welcome to {room_id}, {user_id}!".encode())
        broadcast_message(room_id, "System", f"{user_id} has joined", False)

        while True:
            message = client.recv(1024).decode("utf-8").strip()
            if not message:
                break

            print(f"📩 Message from {user_id} in {room_id}: {message}")
            is_offensive = detect_cyberbullying(message)
            if is_offensive:
                client.send("❌ Warning: Inappropriate content blocked.".encode())
                broadcast_message(room_id, user_id, message, True)
            else:
                client.send(f"✅ Message sent: {message}".encode())
                broadcast_message(room_id, user_id, message, False)

    except ConnectionResetError:
        print(f"🔴 {user_id} forcibly disconnected")
    except Exception as e:
        print(f"⚠️ Error with {user_id}: {e}")
    finally:
        with lock:
            if room_id in rooms and user_id in rooms[room_id]:
                del rooms[room_id][user_id]
                if not rooms[room_id]:
                    del rooms[room_id]
        broadcast_message(room_id, "System", f"{user_id} has left", False)
        client.close()
        print(f"🔴 {user_id} disconnected from {room_id}")

def start():
    server.listen(5)
    print(f"✅ Server started on {HOST}:{PORT}")
    try:
        while True:
            client, addr = server.accept()
            threading.Thread(target=handle_client, args=(client, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("🛑 Server shutting down...")
        server.close()
        with lock:
            for room_id in rooms:
                for client in rooms[room_id].values():
                    client.close()
        exit()

if __name__ == "__main__":
    bind_server()
    start()