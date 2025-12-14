import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import pyaudio
import numpy as np
import speech_recognition as sr
from logic import TranscriberLogic

class TranscriberGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Voice Transcriber App")
        self.root.geometry("1200x800")

        # Instantiate logic
        self.logic = TranscriberLogic()
        self.logic.log_callback = self.log
        self.logic.listen_callback = self.log_listen
        self.logic.write_callback = self.log_write
        self.logic.close_callback = self.root.destroy
        self.logic.clear_write_callback = self.clear_write_box

        # ----------------- GUI Elements -----------------
        # Listening box
        tk.Label(root, text="LISTENING (Raw Speech)").pack()
        self.listen_box = scrolledtext.ScrolledText(root, width=100, height=10, font=("Consolas", 10))
        self.listen_box.pack(pady=5)

        # Writing box
        tk.Label(root, text="WRITING / TRANSCRIPTION").pack()
        self.write_box = scrolledtext.ScrolledText(root, width=100, height=10, font=("Consolas", 10))
        self.write_box.pack(pady=5)

        # Commands box
        tk.Label(root, text="AVAILABLE VOICE COMMANDS").pack()
        self.commands_box = scrolledtext.ScrolledText(root, width=100, height=10, font=("Consolas", 10))
        self.commands_box.pack(pady=5)
        self.commands_box.insert(tk.END,
"""✓ start transcriber → begin writing
✓ pause transcriber → pause writing
✓ stop transcriber → stop writing
✓ resume transcriber → resume writing
✓ save the file → save as default name
✓ save the file as <name> → save with custom name
✓ delete last line → remove previous line
✓ start all over / clear all → clear all writing
✓ show folders → open folder
✓ toggle noise → toggle noise cancellation
✓ enable voice feedback / disable voice feedback
✓ close transcriber → close the app
""")
        self.commands_box.config(state="disabled")

        # System logs
        tk.Label(root, text="SYSTEM LOGS").pack()
        self.log_box = scrolledtext.ScrolledText(root, width=100, height=10, font=("Consolas", 10))
        self.log_box.pack(pady=5)

        # Buttons
        tk.Button(root, text="Start Foreground Listening", command=self.start_foreground).pack(pady=5)
        tk.Button(root, text="Start Background Listening", command=self.start_background).pack(pady=5)
        tk.Button(root, text="Save Now", command=self.save_now).pack(pady=5)
        tk.Button(root, text="Quit", command=root.destroy).pack(pady=20)

    # ----------------- GUI Logging -----------------
    def log(self, msg):
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)

    def log_listen(self, text):
        self.listen_box.insert(tk.END, f"[LISTEN] {text}\n")
        self.listen_box.see(tk.END)

    def log_write(self, text):
        self.write_box.insert(tk.END, f"[WRITE] {text}\n")
        self.write_box.see(tk.END)

    def clear_write_box(self):
        self.write_box.delete("1.0", tk.END)

    # ----------------- Buttons -----------------
    def start_foreground(self):
        threading.Thread(target=self.foreground_loop, daemon=True).start()
        self.log("Foreground listening started...")

    def start_background(self):
        threading.Thread(target=lambda: self.logic.recognizer.listen_in_background(
            self.logic.microphone, self.background_callback), daemon=True).start()
        self.log("Background listening started...")

    def save_now(self):
        path = self.logic.save_transcript()
        messagebox.showinfo("Saved", f"Saved as {path}")
        self.logic.speak(f"File has been saved as {path}")

    # ----------------- Recognition Loops -----------------
    def background_callback(self, recognizer, audio):
        try:
            text = recognizer.recognize_google(audio).lower()
            self.log_listen(text)
            self.logic.handle_command(text)
        except sr.UnknownValueError:
            pass  # ignore unrecognized speech
        except sr.RequestError as e:
            self.log(f"Background error: {e}")
        except Exception as e:
            self.log(f"Background unexpected error: {e}")

    def foreground_loop(self):
        with self.logic.microphone as source:
            self.logic.recognizer.adjust_for_ambient_noise(source)
            self.log("Microphone calibrated. Listening...")
        while True:
            try:
                with self.logic.microphone as source:
                    audio = self.logic.recognizer.listen(source)
                text = self.logic.recognizer.recognize_google(audio).lower()
                self.log_listen(text)
                self.logic.handle_command(text)
            except sr.UnknownValueError:
                continue  # ignore unrecognized speech
            except sr.RequestError as e:
                self.log(f"Foreground error: {e}")
                continue
            except Exception as e:
                self.log(f"Foreground unexpected error: {e}")
                continue
