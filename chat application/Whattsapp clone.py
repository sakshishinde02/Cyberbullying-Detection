import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime

class ChatApp:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("Chat App")
        self.window.geometry("400x600")
        self.window.configure(bg="#ece5dd")

        # Chat Header
        self.header = tk.Frame(self.window, bg="#075e54", height=50)
        self.header.pack(fill="x")

        self.header_label = tk.Label(self.header, text="Chat", fg="white", bg="#075e54", font=("Helvetica", 14, "bold"))
        self.header_label.pack(pady=10)

        # Chat Area
        self.chat_area = scrolledtext.ScrolledText(self.window, wrap=tk.WORD, bg="#ffffff", fg="black", font=("Helvetica", 12))
        self.chat_area.pack(padx=10, pady=5, fill="both", expand=True)
        self.chat_area.config(state=tk.DISABLED)

        # Message Input Area
        self.bottom_frame = tk.Frame(self.window, bg="#ffffff", height=50)
        self.bottom_frame.pack(fill="x", side=tk.BOTTOM)

        self.message_entry = tk.Entry(self.bottom_frame, bg="#ffffff", fg="black", font=("Helvetica", 12))
        self.message_entry.pack(padx=10, pady=5, side=tk.LEFT, fill="x", expand=True)
        self.message_entry.bind("<Return>", self.send_message)  # Send on Enter key

        self.send_button = tk.Button(self.bottom_frame, text="Send", bg="#25d366", fg="white", font=("Helvetica", 12, "bold"), command=self.send_message)
        self.send_button.pack(padx=5, pady=5, side=tk.RIGHT)

        self.window.mainloop()

    def send_message(self, event=None):
        message = self.message_entry.get().strip()
        if message:
            self.display_message("You", message, "#dcf8c6")  # Green bubble for sent messages
            self.message_entry.delete(0, tk.END)

    def display_message(self, sender, message, bg_color):
        self.chat_area.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M")

        # Format message like a chat bubble
        formatted_message = f"{sender} [{timestamp}]:\n{message}\n\n"
        self.chat_area.insert(tk.END, formatted_message, "bubble")
        
        self.chat_area.tag_config("bubble", background=bg_color, foreground="black", font=("Helvetica", 12), lmargin1=10, lmargin2=10)

        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.yview(tk.END)  # Auto-scroll to the latest message


if __name__ == "__main__":
    ChatApp()
