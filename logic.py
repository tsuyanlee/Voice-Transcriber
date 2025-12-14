# logic.py
import os
import subprocess
from datetime import datetime
from docx import Document
import threading
import pyttsx3
import speech_recognition as sr

class TranscriberLogic:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.transcript = []
        self.writing_enabled = False
        self.pending_file_name = None
        self.default_save_folder = "transcriptions"
        self.voice_feedback_enabled = True

        # Callbacks to GUI
        self.log_callback = None
        self.listen_callback = None
        self.write_callback = None
        self.clear_write_callback = None
        self.close_callback = None

        # Noise reduction
        self.noise_enabled = False

    # --------------------- Logging ---------------------
    def log(self, msg):
        if self.log_callback:
            self.log_callback(msg)

    def log_listen(self, text):
        if self.listen_callback:
            self.listen_callback(text)

    def log_write(self, text):
        if self.write_callback:
            self.write_callback(text)

    # --------------------- Speak (Threaded) ---------------------
    def speak(self, text):
        if not self.voice_feedback_enabled:
            return
        threading.Thread(target=self._speak_thread, args=(text,), daemon=True).start()

    def _speak_thread(self, text):
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()

    # --------------------- Timestamp ---------------------
    def timestamp(self):
        return datetime.now().strftime("[%H:%M:%S]")

    # --------------------- Save Document ---------------------
    def save_document(self, filename):
        os.makedirs(self.default_save_folder, exist_ok=True)
        path = os.path.join(self.default_save_folder, f"{filename}.docx")
        doc = Document()
        doc.add_heading("Voice Transcription", level=1)
        doc.add_paragraph("\n".join(self.transcript))
        doc.save(path)
        return path

    def save_transcript(self):
        # Default timestamped name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"transcript_{timestamp}"
        return self.save_document(default_name)

    # --------------------- Noise Toggle ---------------------
    def toggle_noise(self):
        self.noise_enabled = not self.noise_enabled
        if self.noise_enabled:
            self.recognizer.energy_threshold = 200
            self.recognizer.dynamic_energy_threshold = True
        else:
            self.recognizer.energy_threshold = 50
            self.recognizer.dynamic_energy_threshold = False
        self.log(f"[NOISE] Noise cancellation: {self.noise_enabled}")
        self.speak(f"Noise cancellation {'enabled' if self.noise_enabled else 'disabled'}")

    # --------------------- Command Handling ---------------------
    def handle_command(self, text):
        text_lower = text.lower().strip()

        # --------------------- Confirmation Flow ---------------------
        if self.pending_file_name:
            if "yes" in text_lower:
                filename = self.pending_file_name
                path = self.save_document(filename)
                self.log(f"[FILE SAVE] Saved as {path}")
                self.speak(f"File has been saved as {filename}")
                self.pending_file_name = None
                return
            elif "no" in text_lower:
                self.pending_file_name = None
                self.log("[FILE SAVE] Please say the file name again using 'save the file as ...'")
                self.speak("Please say the file name again")
                return
            else:
                # Wait for yes/no confirmation before processing other commands
                self.log("[FILE SAVE] Please say yes or no to confirm file name")
                self.speak("Please say yes or no to confirm the file name")
                return

        # --------------------- Save Commands ---------------------
        if text_lower.startswith("save the file as"):
            name = text_lower.replace("save the file as", "").strip()
            if name:
                self.pending_file_name = name
                self.log(f"[FILE SAVE] Confirmation requested for file: {name}")
                self.speak(f"Are you sure you want to save the file as {name}? Say yes or no")
            return

        elif text_lower == "save the file":
            # save with default timestamped name
            path = self.save_transcript()
            self.log(f"[SAVE] Saved file as {path}")
            self.speak(f"File has been saved as {os.path.basename(path)}")
            return

        # --------------------- Writing Commands ---------------------
        if "start transcriber" in text_lower:
            self.writing_enabled = True
            self.log("[START] Writing enabled")
            self.speak("Writing started")
            return

        if "pause transcriber" in text_lower:
            self.writing_enabled = False
            self.log("[PAUSE] Writing paused")
            self.speak("Writing paused")
            return

        if "stop transcriber" in text_lower:
            self.writing_enabled = False
            self.log("[STOP] Writing stopped")
            self.speak("Writing stopped")
            return

        if "resume transcriber" in text_lower:
            self.writing_enabled = True
            self.log("[RESUME] Writing resumed")
            self.speak("Writing resumed")
            return

        # --------------------- Delete Last Line ---------------------
        if "delete last line" in text_lower:
            if self.transcript:
                removed = self.transcript.pop()
                self.log_write(f"[DELETED] {removed}")
                self.speak("Last line deleted")
            else:
                self.log("[DELETE] Nothing to delete")
                self.speak("Nothing to delete")
            return

        # --------------------- Clear All ---------------------
        if "start all over" in text_lower or "clear all" in text_lower:
            self.transcript.clear()
            if self.clear_write_callback:
                self.clear_write_callback()
            self.log("[RESET] Transcript cleared")
            self.speak("Transcript cleared")
            return

        # --------------------- Show Folders ---------------------
        if "show folders" in text_lower:
            folder = os.getcwd()
            subprocess.Popen(f'explorer "{folder}"')
            self.log(f"[FOLDER] Opened folder: {folder}")
            self.speak("Opened folder")
            return

        # --------------------- Noise Toggle ---------------------
        if "toggle noise" in text_lower:
            self.toggle_noise()
            return

        # --------------------- Voice Feedback Toggle ---------------------
        if "enable voice feedback" in text_lower:
            self.voice_feedback_enabled = True
            self.log("[VOICE FEEDBACK] Enabled")
            self.speak("Voice feedback enabled")
            return

        if "disable voice feedback" in text_lower:
            self.voice_feedback_enabled = False
            self.log("[VOICE FEEDBACK] Disabled")
            return

        # --------------------- Close App ---------------------
        if "close transcriber" in text_lower:
            self.log("[CLOSE] Closing application")
            self.speak("Closing transcriber")
            if self.close_callback:
                self.close_callback()
            return

        # --------------------- Normal Writing ---------------------
        if self.writing_enabled:
            line = f"{self.timestamp()} {text}"
            self.transcript.append(line)
            self.log_write(line)
