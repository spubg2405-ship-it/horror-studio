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
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

STYLE_PROMPT = (
    "2D cartoon horror illustration in the style of SCP Explained and Dr Bob YouTube animation, "
    "bold thick black ink outlines, flat cel-shaded colors, pitch black shadows with glowing bright red eyes "
    "and wide sharp-toothed creepy smile, dramatic red and dark teal lighting, clean 2D vector art, "
    "no text, no watermark"
)

def build_fallback_scenes(topic, num_scenes=40):
    base_rules = (
        ("SURVIVE 7 NIGHTS", f"Warning regarding {topic}. Once midnight strikes, you must survive all seven nights by following every rule.", "2D cartoon horror illustration, terrified boy hiding under bed covers in greyscale while three shadowy family silhouettes with glowing red eyes and sharp teeth peek through bedroom doorway"),
        ("RULE #1: LOCK ALL DOORS", "Rule number one. Lock every door before midnight. If the handle turns slowly, do not make a sound.", "2D cartoon horror art, dark hallway door slightly open with tall black shadow monster having glowing red eyes and wide sharp-toothed grin"),
        ("NIGHT 2 | 01:30 AM", "Night two begins. The house goes dead silent. Something is standing just outside your room.", "2D cartoon creepypasta art, long dark corridor at night with elongated black creature with cone head sitting in chair under flickering green fluorescent light"),
        ("RULE #2: IGNORE HIM", "Rule number two. If you see a tall figure in the hallway writing on a clipboard, walk past and ignore him completely.", "2D cartoon horror illustration, tall thin black monster wearing white coat with glowing eyes sitting in dark room, bold black outlines"),
        ("NIGHT 3 | 02:15 AM", "Night three. Tapping starts on your bedroom window, three slow knocks.", "2D cartoon horror art, pale creepy girl with long black hair, glowing red eyes and wide sharp-toothed smile staring through dark bedroom window at night with yellow crescent moon"),
        ("RULE #3: DON'T OPEN", "Rule number three. No matter how much she begs outside the window, never unlatch the glass.", "2D cartoon horror illustration, close up of pale creepy ghost face with bright red eyes and sharp teeth pressed against glass window at night"),
        ("NIGHT 4 | 03:00 AM", "Night four, three AM. Your bedroom door creaks open, and a familiar voice whispers, are you asleep?", "2D cartoon horror style, pitch black doorway with two tall dark figures having glowing red eyes and creepy sharp grins staring at bed"),
        ("RULE #4: PRETEND TO SLEEP", "Rule number four. Keep your eyes shut tight. If you blink or breathe too loudly, they will know you are awake.", "2D cartoon horror art, sweating scared boy under blanket in dark bedroom with giant red glowing eyes looming in darkness behind him"),
        ("NIGHT 5 | 03:45 AM", "Night five. Someone who looks exactly like your mother or teacher walks into the hall, smiling too wide.", "2D cartoon horror illustration, woman smiling calmly on left half of face while right half reveals terrifying red monstrous skull eye and sharp teeth, bold outlines"),
        ("RULE #5: DON'T SCREAM", "Rule number five. When you see her true face in the hallway mirror, cover your mouth and do not scream.", "2D cartoon horror art, terrified person covering mouth in dark hallway as distorted smiling monster with red eyes passes by"),
        ("NIGHT 6 | 04:20 AM", "Night six. Every unplugged screen in the house turns on with red static.", "2D cartoon horror illustration, dark living room with glowing red CRT screen showing creepy grinning face with glowing eyes"),
        ("RULE #6: STAY IN THE DARK", "Rule number six. Do not turn on the bedroom light until the clock hits six AM.", "2D cartoon horror art, hand reaching toward light switch in pitch black room while shadowy clawed hand reaches from darkness"),
        ("NIGHT 7 | 05:00 AM", "The final night. One hour remains until sunrise. Every creature in the house is outside your door.", "2D cartoon horror illustration, wooden bedroom door shaking with multiple pairs of glowing red eyes and sharp teeth peeking through cracks"),
        ("RULE #7: SURVIVE UNTIL 6 AM", "Rule number seven, the final rule. Never open the door until sunlight hits your floor.", "2D cartoon horror art, dark bedroom door with bright warm morning sunlight shining through keyhole while black shadows retreat")
    )
    scenes = list()
    total_base = len(base_rules)
    for i in range(num_scenes):
        ov, nar, vis = base_rules[i % total_base]
        scenes.append({
            "scene": i + 1,
            "overlay": ov,
            "narration": nar,
            "visual": vis
        })
    return scenes

def generate_script(topic, num_scenes, out_dir):
    prompt = (
        f'Create a viral YouTube 2D Cartoon Horror "Survive 7 Nights / 7 Rules" script about "{topic}" '
        f'with {num_scenes} short scenes. Return ONLY a JSON array of objects with keys: scene, overlay, narration, visual.'
    )
    scenes = None
    try:
        encoded = urllib.parse.quote(prompt)
        api_url = "https://pollinations.ai" + encoded + "?json=true"
        resp = requests.get(api_url, timeout=60)
        raw = resp.text.strip()
        start_idx = raw.find(chr(91))
        end_idx = raw.rfind(chr(93))
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            parsed = json.loads(raw[start_idx:end_idx + 1])
            if isinstance(parsed, list) and len(parsed) >= 5:
                scenes = parsed
    except Exception:
        scenes = None

    if not scenes:
        scenes = build_fallback_scenes(topic, num_scenes)

    with open(os.path.join(out_dir, "script.json"), "w", encoding="utf-8") as f:
        json.dump(scenes, f, ensure_ascii=False, indent=2)
    return scenes

def download_image(visual_prompt, idx, out_dir):
    img_path = os.path.join(out_dir, f"scene_{idx:03d}.png")
    full_prompt = f"{visual_prompt}, {STYLE_PROMPT}"
    encoded = urllib.parse.quote(full_prompt)
    seed = random.randint(1, 999999)
    img_url = "https://pollinations.ai" + encoded + f"?width=1280&height=720&model=flux&nologo=true&seed={seed}"
    for _ in range(3):
        try:
            r = requests.get(img_url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 5000:
                with open(img_path, "wb") as f:
                    f.write(r.content)
                return img_path
        except Exception:
            time.sleep(2)
    Image.new("RGB", (1280, 720), (15, 15, 20)).save(img_path)
    return img_path

async def make_tts(text, idx, out_dir, voice="en-US-ChristopherNeural"):
    audio_path = os.path.join(out_dir, f"voice_{idx:03d}.mp3")
    communicate = edge_tts.Communicate(text, voice, rate="-6%", pitch="-4Hz")
    await communicate.save(audio_path)
    return audio_path

def apply_comic_horror_overlay(img_path, overlay_text, scene_num, out_dir):
    img = Image.open(img_path).convert("RGB").resize((1280, 720))
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = ImageEnhance.Color(img).enhance(1.15)

    draw = ImageDraw.Draw(img)
    try:
        font_big = ImageFont.truetype("impact.ttf", 48)
        font_rec = ImageFont.truetype("arialbd.ttf", 22)
    except Exception:
        try:
            font_big = ImageFont.truetype("arialbd.ttf", 42)
            font_rec = ImageFont.truetype("arialbd.ttf", 22)
        except Exception:
            font_big = ImageFont.load_default()
            font_rec = ImageFont.load_default()

    draw.ellipse((35, 30, 53, 48), fill=(255, 30, 30))
    draw.text((62, 27), f"REC  |  {9 + (scene_num % 3)}:0{scene_num % 9} PM", fill=(255, 255, 255), font=font_rec)

    if overlay_text:
        text = overlay_text.upper()
        x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font_big)
        tw = x1 - x0
        x = (1280 - tw) // 2
        y = 620
        for dx in (-3, -2, 0, 2, 3):
            for dy in (-3, -2, 0, 2, 3):
                draw.text((x + dx, y + dy), text, fill=(0, 0, 0), font=font_big)
        color = (255, 45, 45) if ("RULE" in text or "DON'T" in text) else (255, 255, 255)
        draw.text((x, y), text, fill=color, font=font_big)

    out_path = os.path.join(out_dir, f"frame_{scene_num:03d}.png")
    img.save(out_path)
    return out_path

def create_viral_thumbnail(scene_img_path, out_dir):
    thumb = Image.new("RGB", (1280, 720), (225, 25, 25))
    draw = ImageDraw.Draw(thumb)

    art = Image.open(scene_img_path).convert("RGB").resize((660, 640))
    draw.rectangle((570, 30, 1250, 690), fill=(255, 255, 255), outline=(0, 0, 0), width=6)
    thumb.paste(art, (580, 40))

    try:
        font_huge = ImageFont.truetype("impact.ttf", 125)
    except Exception:
        font_huge = ImageFont.load_default()

    draw.text((55, 75), "DON'T", fill=(255, 255, 255), font=font_huge)
    draw.text((55, 215), "OPEN", fill=(15, 15, 15), font=font_huge)

    draw.line(((160, 420), (320, 520), (540, 460)), fill=(0, 0, 0), width=26)
    draw.line(((160, 420), (320, 520), (540, 460)), fill=(255, 255, 255), width=14)
    draw.polygon(((565, 452), (510, 425), (522, 495)), fill=(255, 255, 255), outline=(0, 0, 0))

    thumb.save(os.path.join(out_dir, "THUMBNAIL.png"))

class MiniHorrorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Horror Studio - 2D Cartoon Horror")
        self.root.geometry("520x400")
        self.root.resizable(False, False)
