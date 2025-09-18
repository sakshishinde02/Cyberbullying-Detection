import socket
import select
import sys
import time
import pickle
import os
from sklearn.feature_extraction.text import TfidfVectorizer

# Load the trained ML model and vectorizer vocabulary
BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Get current script directory

try:
    MODEL_PATH = os.path.join(BASE_DIR, "LinearSVC.pkl")
    VECTOR_PATH = os.path.join(BASE_DIR, "tfidf_vector_vocabulary.pkl")
    STOPWORDS_PATH = os.path.join(BASE_DIR, "stopwords.txt")

    model = pickle.load(open(MODEL_PATH, 'rb'))  # Load SVM model
    vocabulary = pickle.load(open(VECTOR_PATH, 'rb'))  # Load vectorizer vocabulary

    # Load stopwords
    with open(STOPWORDS_PATH, "r") as f:
        stopwords = f.read().split("\n")

    tfidf_vectorizer = TfidfVectorizer(stop_words=stopwords, lowercase=True, vocabulary=vocabulary)

except Exception as e:
    print(f"Error loading model/vectorizer: {e}")
    sys.exit(1)

# Set up client socket
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
IP_address = "127.0.0.1"
port = 12345

try:
    server.connect((IP_address, port))
    print("✅ Connected to server!")
except socket.error as e:
    print(f"❌ Connection failed: {e}")
    sys.exit(1)

# User authentication
user_id = input("Enter your user ID: ")
room_id = input("Enter room ID: ")

server.send(str.encode(user_id))
time.sleep(0.1)
server.send(str.encode(room_id))

# Cyberbullying Detection Function
def detect_bullying(message):
    """Detects if a message contains cyberbullying content."""
    try:
        vectorized_msg = tfidf_vectorizer.transform([message])  # Use transform() instead of fit_transform()
        prediction = model.predict(vectorized_msg)

        if prediction == 0:
            print("✅ Message is safe")
            return False
        else:
            print("🚨 Bullying detected! Message hidden.")
            return True
    except Exception as e:
        print(f"⚠️ Error in prediction: {e}")
        return False

# Main chat loop
try:
    while True:
        socket_list = [sys.stdin, server]
        read_socket, _, _ = select.select(socket_list, [], [])

        for socks in read_socket:
            if socks == server:
                message = socks.recv(1024).decode()

                if message == "FILE":
                    file_name = socks.recv(1024).decode()
                    file_size = int(socks.recv(1024).decode())
                    sender = socks.recv(1024).decode()

                    file_path = os.path.join(BASE_DIR, file_name)
                    print(f"📁 Receiving file: {file_name} ({file_size} bytes) from {sender}")

                    with open(file_path, "wb") as file:
                        total_received = 0
                        while total_received < file_size:
                            data = socks.recv(1024)
                            total_received += len(data)
                            file.write(data)

                    print(f"✅ File received: {file_path}")

                else:
                    print(message)  # Print received message

            else:
                message = sys.stdin.readline().strip()

                if detect_bullying(message):  # Check for bullying before sending
                    print("🚫 Message blocked due to bullying content.")
                else:
                    server.send(message.encode())
                    print(f"<You> {message}")

except KeyboardInterrupt:
    print("\n🔌 Disconnecting from server...")
    server.close()
    sys.exit(0)

except Exception as e:
    print(f"⚠️ Error: {e}")
    server.close()
    sys.exit(1)
