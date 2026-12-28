import os
import sys
import json
import time
import random
import asyncio
import threading
import subprocess
import urllib.parse
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

STYLE = "2D cartoon horror art in style of SCP Explained, thick black ink outlines, flat cel-shaded colors, pitch black shadows, glowing bright red eyes, sharp teeth grin, no text, no watermark"

RULES = (
    ("SURVIVE 7 NIGHTS", "Once midnight strikes, you must survive all seven nights by following every rule.", "terrified boy hiding under blanket in dark room while shadowy figures with glowing red eyes peek through doorway"),
    ("RULE #1: LOCK DOORS", "Rule number one. Lock every door before midnight. If the handle turns slowly, make no sound.", "dark hallway wooden door slightly open with black shadow monster having glowing red eyes and sharp teeth"),
    ("NIGHT 2 | 01:30 AM", "Night two begins. The house goes dead silent. Something is standing outside your room.", "long dark corridor at night with tall thin black creature sitting in chair under green flickering light"),
    ("RULE #2: IGNORE HIM", "Rule number two. If you see a tall figure writing on a clipboard, walk past and ignore him.", "tall black monster in white coat with glowing eyes sitting in dark hospital hallway"),
    ("NIGHT 3 | 02:15 AM", "Night three. Tapping starts on your bedroom window, three slow knocks.", "pale creepy girl with long black hair, glowing red eyes and wide sharp-toothed smile outside dark window at night"),
    ("RULE #3: DON'T OPEN", "Rule number three. No matter how much she begs outside the window, never unlatch the glass.", "close up of pale creepy ghost face with bright red eyes and sharp teeth pressed against dark window glass"),
    ("NIGHT 4 | 03:00 AM", "Night four, three AM. Your bedroom door creaks open, and a voice whispers, are you asleep?", "pitch black doorway with two tall shadow figures having glowing red eyes and sharp grins staring at bed"),
    ("RULE #4: PRETEND SLEEP", "Rule number four. Keep your eyes shut tight. If you blink or breathe loudly, they know.", "sweating scared boy under blanket in dark bedroom with giant glowing red eyes looming behind him"),
    ("NIGHT 5 | 03:45 AM", "Night five. Someone who looks like your mother walks into the hall, smiling too wide.", "woman smiling calmly on left half of face while right half reveals terrifying red monstrous eye and sharp teeth"),
    ("RULE #5: DON'T SCREAM", "Rule number five. When you see her true face, cover your mouth and do not scream.", "terrified person covering mouth in dark hallway as smiling monster with red eyes passes by"),
    ("NIGHT 6 | 04:20 AM", "Night six. Every unplugged screen in the house turns on with red static.", "dark living room with glowing red CRT TV showing creepy grinning face with glowing eyes"),
    ("RULE #6: STAY IN DARK", "Rule number six. Do not turn on the bedroom light until the clock hits six AM.", "hand reaching toward light switch in pitch black room while shadowy clawed hand reaches from darkness"),
    ("NIGHT 7 | 05:00 AM", "The final night. One hour remains until sunrise. Every creature is outside your door.", "wooden bedroom door shaking with multiple pairs of glowing red eyes peeking through cracks"),
    ("RULE #7: SURVIVE 6 AM", "Rule number seven, the final rule. Never open the door until sunlight hits your floor.", "dark bedroom door with bright warm morning sunlight shining through keyhole while black shadows retreat")
)

def get_img(prompt, idx, folder):
    path = os.path.join(folder, f"scene_{idx:03d}.png")
    q = urllib.parse.quote(f"{prompt}, {STYLE}")
    url = "https://pollinations.ai" + q + f"?width=1280&height=720&model=flux&nologo=true&seed={random.randint(1,999999)}"
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 5000:
                with open(path, "wb") as f:
                    f.write(r.content)
                return path
        except Exception:
            time.sleep(2)
    Image.new("RGB", (1280, 720), (15, 15, 20)).save(path)
    return path

async def get_tts(text, idx, folder):
    path = os.path.join(folder, f"voice_{idx:03d}.mp3")
    await edge_tts.Communicate(text, "en-US-ChristopherNeural", rate="-6%", pitch="-4Hz").save(path)
    return path

def style_frame(img_path, text, idx, folder):
    img = Image.open(img_path).convert("RGB").resize((1280, 720))
    img = ImageEnhance.Contrast(img).enhance(1.18)
    draw = ImageDraw.Draw(img)
    try:
        f_big = ImageFont.truetype("impact.ttf", 48)
        f_rec = ImageFont.truetype("arialbd.ttf", 22)
    except Exception:
        f_big = ImageFont.load_default()
        f_rec = ImageFont.load_default()
    draw.ellipse((35, 30, 53, 48), fill=(255, 30, 30))
    draw.text((62, 27), f"REC | {9 + (idx % 3)}:0{idx % 9} PM", fill=(255, 255, 255), font=f_rec)
    if text:
        t = text.upper()
        x0, y0, x1, y1 = draw.textbbox((0, 0), t, font=f_big)
        x, y = (1280 - (x1 - x0)) // 2, 620
        for dx in (-3, 0, 3):
            for dy in (-3, 0, 3):
                draw.text((x + dx, y + dy), t, fill=(0, 0, 0), font=f_big)
        draw.text((x, y), t, fill=(255, 45, 45) if ("RULE" in t or "DON'T" in t) else (255, 255, 255), font=f_big)
    out = os.path.join(folder, f"frame_{idx:03d}.png")
    img.save(out)
    return out

def make_thumb(img_path, folder):
    thumb = Image.new("RGB", (1280, 720), (225, 25, 25))
    draw = ImageDraw.Draw(thumb)
    art = Image.open(img_path).convert("RGB").resize((660, 640))
    draw.rectangle((570, 30, 1250, 690), fill=(255, 255, 255), outline=(0, 0, 0), width=6)
    thumb.paste(art, (580, 40))
    try:
        fh = ImageFont.truetype("impact.ttf", 125)
    except Exception:
        fh = ImageFont.load_default()
    draw.text((55, 75), "DON'T", fill=(255, 255, 255), font=fh)
    draw.text((55, 215), "OPEN", fill=(15, 15, 15), font=fh)
    draw.line(((160, 420), (320, 520), (540, 460)), fill=(0, 0, 0), width=26)
    draw.line(((160, 420), (320, 520), (540, 460)), fill=(255, 255, 255), width=14)
    draw.polygon(((565, 452), (510, 425), (522, 495)), fill=(255, 255, 255), outline=(0, 0, 0))
    thumb.save(os.path.join(folder, "THUMBNAIL.png"))

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("2D Horror Studio")
        self.root.geometry("500x380")
        self.root.configure(bg="#0e0e12")
        self.t0 = None
        self.run = False
        self.folder = None

        tk.Label(root, text="2D HORROR STUDIO (7 NIGHTS)", fg="#ff3b3b", bg="#0e0e12", font=("Segoe UI", 13, "bold")).pack(pady=(14, 4))
        self.topic = tk.Entry(root, width=50, bg="#1a1a22", fg="#fff", insertbackground="#fff", font=("Segoe UI", 10), relief="flat")
        self.topic.pack(ipady=7, padx=20)
        self.topic.focus()

        bf = tk.Frame(root, bg="#0e0e12")
        bf.pack(pady=10)
        self.btn = tk.Button(bf, text="BOSHLASH", command=self.start, bg="#d92626", fg="#fff", font=("Segoe UI", 10, "bold"), relief="flat", width=16)
        self.btn.pack(side="left", padx=6, ipady=4)
        self.obtn = tk.Button(bf, text="PAPKANI OCHISH", command=self.open_dir, bg="#262632", fg="#aaa", font=("Segoe UI", 9, "bold"), relief="flat", width=16, state="disabled")
        self.obtn.pack(side="left", padx=6, ipady=5)

        sf = tk.Frame(root, bg="#0e0e12")
        sf.pack(fill="x", padx=25)
        self.plbl = tk.Label(sf, text="0%", fg="#00ff88", bg="#0e0e12", font=("Segoe UI", 18, "bold"))
        self.plbl.pack(side="left")
        self.tlbl = tk.Label(sf, text="00:00", fg="#888", bg="#0e0e12", font=("Segoe UI", 10))
        self.tlbl.pack(side="right", pady=6)

        self.bar = ttk.Progressbar(root, orient="horizontal", length=450, mode="determinate")
        self.bar.pack(pady=4)
        self.slbl = tk.Label(root, text="Holat: Tayyor", fg="#eee", bg="#0e0e12", font=("Segoe UI", 9, "bold"), anchor="w")
        self.slbl.pack(fill="x", padx=25)
        self.logs = tk.Text(root, height=6, width=55, bg="#08080b", fg="#00ff88", font=("Consolas", 8), relief="flat", state="disabled")
        self.logs.pack(padx=25, pady=8)

    def log(self, m):
        self.root.after(0, lambda: self._log(m))

    def _log(self, m):
        self.logs.config(state="normal")
        self.logs.insert("end", m + "\n")
        self.logs.see("end")
        self.logs.config(state="disabled")

    def ui(self, p, s):
        self.root.after(0, lambda: self._ui(p, s))

    def _ui(self, p, s):
        self.bar.configure(value=p)
        self.plbl.config(text=f"{int(p)}%")
        self.slbl.config(text=f"Holat: {s}")

    def tick(self):
        if self.run and self.t0:
            m, s = divmod(int(time.time() - self.t0), 60)
            self.tlbl.config(text=f"{m:02d}:{s:02d}")
            self.root.after(1000, self.tick)

    def open_dir(self):
        if self.folder and os.path.exists(self.folder):
            subprocess.Popen(f'explorer "{self.folder}"')

    def start(self):
        t = self.topic.get().strip()
        if not t:
            messagebox.showwarning("Diqqat", "Mavzu yozing!")
            return
        self.btn.config(state="disabled", text="ISHLAMOQDA...")
        self.t0 = time.time()
        self.run = True
        self.tick()
        threading.Thread(target=self.work, args=(t,), daemon=True).start()

    def work(self, topic):
        base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.getcwd()
        folder = os.path.join(base, "VIDEOS", "Horror_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
        os.makedirs(folder, exist_ok=True)
        self.folder = folder
