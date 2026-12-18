
import tkinter as tk
from tkinter import filedialog, messagebox
import sounddevice as sd
import wave
import subprocess
import threading
import queue
import os
import tempfile
import re
from datetime import datetime

#initializare whisper

WHISPER_EXE = r"C:\Users\atutu\Desktop\whisper\whisper-cli.exe"
MODEL_PATH = r"C:\Users\atutu\Desktop\whisper\models\ggml-small.bin"

SAMPLE_RATE = 16000  # 16 kHz
CHANNELS = 1
CHUNK_DURATION = 5  # secunde


TRANSCRIPT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "transcriere.txt"
)


open(TRANSCRIPT_FILE, "a", encoding="utf-8").close()

#variabile
recording = False
stop_event = threading.Event()
messages = queue.Queue()



def transcribe_audio(audio_data):
    temp_file = os.path.join(                          #fac un fisier temporar pentru a salva fragmentul audio
        tempfile.gettempdir(), "psa_audio_chunk.wav"
    )

    with wave.open(temp_file, "wb") as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio_data.tobytes())

    command = [
        WHISPER_EXE,
        "-m", MODEL_PATH,
        "-f", temp_file,
        "-l", "ro",
        "-nt"
    ]

    result = subprocess.run(   #executam comanda pt rulare whisper
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip() or "Eroare Whisper."
        )

    text = result.stdout.strip()

    text = re.sub(
        r"\[\d{2}:\d{2}:\d{2}\.\d+\s*-->\s*"
        r"\d{2}:\d{2}:\d{2}\.\d+\]",
        "",
        text
    )

    return text.strip()



def save_to_transcript(text):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(TRANSCRIPT_FILE, "a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {text}\n")



def recording_worker():
    global recording

    try:
        while not stop_event.is_set():

            audio = sd.rec(
                int(CHUNK_DURATION * SAMPLE_RATE),
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype="int16"
            )

            sd.wait()

            if stop_event.is_set():
                break

            messages.put(("status", "Procesez fragmentul audio..."))

            recognized_text = transcribe_audio(audio)

            if recognized_text:
                save_to_transcript(recognized_text)
                messages.put(("text", recognized_text))

        messages.put(("status", "Înregistrare oprită."))

    except Exception as error:
        messages.put(("error", str(error)))

    finally:
        recording = False
        messages.put(("stopped", None))


#butonase 

def start_recording():
    global recording

    if recording:
        return

    if not os.path.isfile(WHISPER_EXE):
        messagebox.showerror(
            "Eroare",
            "Nu am găsit whisper-cli.exe. Verifică locația."
        )
        return

    if not os.path.isfile(MODEL_PATH):
        messagebox.showerror(
            "Eroare",
            "Nu am găsit modelul ggml-small.bin."
        )
        return

    recording = True
    stop_event.clear()

    start_button.config(state="disabled")
    stop_button.config(state="normal")

    status_label.config(
        text="Ascult microfonul...",
        foreground="green"
    )

    thread = threading.Thread(
        target=recording_worker,
        daemon=True
    )
    thread.start()


def stop_recording():
    if recording:
        stop_event.set()

        status_label.config(
            text="Oprire în curs...",
            foreground="orange"
        )

        stop_button.config(state="disabled")



def save_transcription():
    text = text_area.get("1.0", tk.END).strip()

    if not text:
        messagebox.showwarning(
            "Atenție",
            "Nu există text de salvat."
        )
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Fișiere text", "*.txt")],
        title="Salvează transcrierea"
    )

    if file_path:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(text)

        messagebox.showinfo(
            "Succes",
            "Transcrierea a fost salvată!"
        )


def clear_text():
    text_area.delete("1.0", tk.END)


#ce se intampla in interfata

def process_messages():
    global recording

    try:
        while True:
            message_type, content = messages.get_nowait()

            if message_type == "text":
                text_area.insert(tk.END, content + "\n")
                text_area.see(tk.END)

            elif message_type == "status":
                status_label.config(text=content)

            elif message_type == "error":
                messagebox.showerror("Eroare", content)

            elif message_type == "stopped":
                recording = False

                start_button.config(state="normal")
                stop_button.config(state="disabled")

                status_label.config(
                    text="Înregistrare oprită.",
                    foreground="red"
                )

    except queue.Empty:
        pass

    root.after(100, process_messages)

#interfata mea 

root = tk.Tk()
root.title("Recunoaștere vocală live")
root.geometry("800x600")
root.minsize(600, 450)
root.configure(bg="#fce4ec")

title_label = tk.Label(
    root,
    text="RECUNOAȘTERE VOCALĂ LIVE",
    font=("Arial", 20, "bold"),
    bg="#fce4ec",
    fg="#ad1457"
)
title_label.pack(pady=20)

subtitle_label = tk.Label(
    root,
    text="Transcriere automată în limba română - Whisper.cpp",
    font=("Arial", 11),
    bg="#fce4ec",
    fg="#6d4c55"
)
subtitle_label.pack(pady=5)

# Butoane pornire și oprire
buttons_frame = tk.Frame(root, bg="#fce4ec")
buttons_frame.pack(pady=20)

start_button = tk.Button(
    buttons_frame,
    text="PORNEȘTE ÎNREGISTRAREA",
    font=("Arial", 11, "bold"),
    bg="#f48fb1",
    fg="white",
    width=24,
    height=2,
    command=start_recording
)
start_button.grid(row=0, column=0, padx=10)

stop_button = tk.Button(
    buttons_frame,
    text="OPREȘTE ÎNREGISTRAREA",
    font=("Arial", 11, "bold"),
    bg="#e57373",
    fg="white",
    width=24,
    height=2,
    command=stop_recording,
    state="disabled"
)
stop_button.grid(row=0, column=1, padx=10)

#cum se simte aplicatia
status_label = tk.Label(
    root,
    text="Aplicația este pregătită.",
    font=("Arial", 10, "italic"),
    bg="#fce4ec",
    fg="#ad1457"
)
status_label.pack(pady=5)

#partea de text
text_label = tk.Label(
    root,
    text="Text recunoscut:",
    font=("Arial", 12, "bold"),
    bg="#fce4ec"
)
text_label.pack(anchor="w", padx=30, pady=(15, 5))

text_frame = tk.Frame(root, bg="#fce4ec")
text_frame.pack(fill="x", padx=30, pady=5)

scrollbar = tk.Scrollbar(text_frame)
scrollbar.pack(side="right", fill="y")

text_area = tk.Text(
    text_frame,
    font=("Arial", 12),
    wrap="word",
    height=10,
    bg="#fff7fa",
    fg="#4a3038",
    yscrollcommand=scrollbar.set,
    padx=10,
    pady=10
)
text_area.pack(side="left", fill="x", expand=True)

scrollbar.config(command=text_area.yview)

#buton de salvare si stergere
bottom_frame = tk.Frame(root, bg="#fce4ec")
bottom_frame.pack(pady=15)

save_button = tk.Button(
    bottom_frame,
    text="SALVEAZĂ TRANSCRIEREA",
    font=("Arial", 10, "bold"),
    bg="#ec6fa9",
    fg="white",
    width=23,
    height=2,
    command=save_transcription
)
save_button.grid(row=0, column=0, padx=10)

clear_button = tk.Button(
    bottom_frame,
    text="ȘTERGE TEXTUL",
    font=("Arial", 10, "bold"),
    bg="#c48b9f",
    fg="white",
    width=18,
    height=2,
    command=clear_text
)
clear_button.grid(row=0, column=1, padx=10)

root.after(100, process_messages)


def close_application():
    if recording:
        stop_event.set()

    root.destroy()


root.protocol("WM_DELETE_WINDOW", close_application)

root.mainloop()