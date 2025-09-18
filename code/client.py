import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

class ChatClientGUI:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("WhatsApp Chat")
        self.window.geometry("450x700")
        self.window.configure(bg="#075E54")

        self.home_frame = tk.Frame(self.window, bg="#ECE5DD")
        self.home_frame.pack(fill="both", expand=True)

        tk.Label(self.home_frame, text="Welcome to WhatsApp Chat", bg="#075E54", fg="white",
                 font=("Segoe UI", 16, "bold")).pack(pady=10, fill="x")
        tk.Label(self.home_frame, text="Your Name:", bg="#ECE5DD", font=("Segoe UI", 12)).pack(pady=5)
        self.username_entry = tk.Entry(self.home_frame, font=("Segoe UI", 12), bg="#FFFFFF", relief="flat",
                                       borderwidth=2)
        self.username_entry.pack(pady=5, padx=20)

        tk.Label(self.home_frame, text="Group Name (Optional):", bg="#ECE5DD", font=("Segoe UI", 12)).pack(pady=5)
        self.group_entry = tk.Entry(self.home_frame, font=("Segoe UI", 12), bg="#FFFFFF", relief="flat", borderwidth=2)
        self.group_entry.pack(pady=5, padx=20)

        self.connect_button = tk.Button(self.home_frame, text="Join Chat", bg="#25D366", fg="white",
                                        font=("Segoe UI", 12, "bold"), relief="flat", command=self.connect_to_server)
        self.connect_button.pack(pady=20)

        self.chat_frame = tk.Frame(self.window, bg="#ECE5DD")
        self.chat_area = scrolledtext.ScrolledText(self.chat_frame, wrap=tk.WORD, bg="#ECE5DD", fg="black",
                                                   font=("Segoe UI", 11), relief="flat", borderwidth=0, height=25)
        self.chat_area.pack(padx=10, pady=5, fill="both", expand=True)
        self.chat_area.config(state=tk.DISABLED)

        self.bottom_frame = tk.Frame(self.chat_frame, bg="#F0F0F0")
        self.bottom_frame.pack(fill="x", side=tk.BOTTOM)

        self.message_entry = tk.Entry(self.bottom_frame, bg="#FFFFFF", fg="black", font=("Segoe UI", 11),
                                      relief="flat", borderwidth=2, state=tk.DISABLED)
        self.message_entry.pack(padx=10, pady=5, side=tk.LEFT, fill="x", expand=True)
        self.message_entry.bind("<Return>", self.send_message)

        self.send_button = tk.Button(self.bottom_frame, text="Send", bg="#25D366", fg="white",
                                     font=("Segoe UI", 11, "bold"), relief="flat", command=self.send_message,
                                     state=tk.DISABLED)
        self.send_button.pack(padx=5, pady=5, side=tk.RIGHT)

        self.client = None
        self.connected = False
        self.HOST = "127.0.0.1"
        self.PORT = 12346  # Will adjust this based on server

        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.window.mainloop()

    def connect_to_server(self):
        username = self.username_entry.get().strip()
        groupname = self.group_entry.get().strip()
        if not username:
            messagebox.showerror("Error", "Username is required!")
            return

        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.client.connect((self.HOST, self.PORT))
            self.client.send(username.encode("utf-8"))
            self.client.send(groupname.encode("utf-8") if groupname else "DIRECT".encode())

            self.connected = True
            self.home_frame.pack_forget()
            self.chat_frame.pack(fill="both", expand=True)
            self.message_entry.config(state=tk.NORMAL)
            self.send_button.config(state=tk.NORMAL)
            self.display_message("System", "Connected to chat!", "#D9F9D9", "center")

            threading.Thread(target=self.receive_messages, daemon=True).start()
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {e}")
            self.client = None

    def send_message(self, event=None):
        if not self.connected:
            return
        message = self.message_entry.get().strip()
        if message:
            try:
                self.client.send(message.encode("utf-8"))
                self.message_entry.delete(0, tk.END)
            except:
                self.disconnect("Failed to send message")

    def receive_messages(self):
        while self.connected:
            try:
                response = self.client.recv(1024).decode("utf-8").strip()
                if response:
                    if "❌ Warning" in response:
                        self.display_message("Warning", "Inappropriate content detected!", "#FFCCCC", "center")
                    elif "✅ Message sent" in response:
                        msg = response.split("✅ Message sent: ", 1)[1]
                        self.display_message(self.username_entry.get(), msg, "#DCF8C6", "right")
                    elif response.startswith("["):
                        parts = response.split(" ", 3)
                        if len(parts) >= 4:
                            sender = parts[1].strip(":")
                            msg = parts[3]
                            bg_color = "#DCF8C6" if sender == self.username_entry.get() else "#FFFFFF"
                            justify = "right" if sender == self.username_entry.get() else "left"
                            self.display_message(sender, msg, bg_color, justify)
                        else:
                            self.display_message("Server", response, "#FFFFFF", "left")
                    else:
                        self.display_message("Server", response, "#FFFFFF", "left")
            except:
                self.disconnect("Connection lost")
                break

    def display_message(self, sender, message, bg_color, justify):
        self.chat_area.config(state=tk.NORMAL)
        tag = f"{sender}_{id(message)}"
        timestamp = "" if sender in ("System", "Warning") else "  "
        self.chat_area.insert(tk.END, f"{sender}: {message}{timestamp}\n", tag)
        self.chat_area.tag_config(tag, background=bg_color, foreground="black",
                                  font=("Segoe UI", 11), lmargin1=10, rmargin=10,
                                  justify=justify, spacing1=5, spacing3=5, wrap="word")
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.yview(tk.END)

    def disconnect(self, reason=""):
        if self.connected:
            self.connected = False
            if self.client:
                self.client.close()
            self.display_message("System", f"Disconnected: {reason}", "#FFCCCC", "center")
            self.message_entry.config(state=tk.DISABLED)
            self.send_button.config(state=tk.DISABLED)
            self.chat_frame.pack_forget()
            self.home_frame.pack(fill="both", expand=True)

    def on_closing(self):
        self.disconnect("Window closed")
        self.window.destroy()

if __name__ == "__main__":
    ChatClientGUI()