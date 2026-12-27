import os
import re
import json
import time
import random
import asyncio
import subprocess
import urllib.parse
from datetime import datetime
import tkinter as tk
from tkinter import simpledialog, messagebox
import requests
import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

STYLE_PROMPT = (
    "2D dark vector horror illustration style, analog horror VHS aesthetic, "
    "creepy shadows, stark contrast, eerie midnight lighting, cinematic framing, "
    "no text, no watermark, detailed background"
)

def ask_topic_only():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    topic = simpledialog.askstring(
        "Horror Studio",
        "Video mavzusini yozing (va OK bosing):",
        parent=root
    )
    root.destroy()
    return topic.strip() if topic else None

def build_fallback_scenes(topic, num_scenes=40):
    base_rules = [
        ("NIGHT 1 | 00:00 AM", f"Warning regarding {topic}. Once midnight strikes, you must survive all seven nights by following every rule without hesitation.", "dark suburban house exterior at midnight, eerie fog, dim streetlight, 2D horror vector art"),
        ("RULE #1 | LOCK ALL DOORS", "Rule number one. Check every door and window before 12:15 AM. If a lock feels warm to the touch, do not open it.", "close up of heavy wooden front door with brass deadbolt in dark hallway, creepy shadow under door"),
        ("NIGHT 2 | 01:30 AM", "Night two begins. The house grows unnaturally quiet. Even the ticking of the hallway clock seems to slow down.", "long empty dark corridor with antique grandfather clock at 1:30 AM, moonlight through window"),
        ("RULE #2 | IGNORE THE WHISPERS", "Rule number two. If you hear someone calling your name in a familiar voice from the hallway, stay inside your room and do not answer.", "closed bedroom door from inside dark room, faint eerie silhouette standing outside frosted glass"),
        ("NIGHT 3 | 02:15 AM", "Night three. Shadows in the corners of the ceiling appear deeper than usual, stretching toward your bed.", "dark bedroom ceiling corner with unsettling elongated shadow figure, dim nightlight"),
        ("RULE #3 | DO NOT LOOK OUTSIDE", "Rule number three. If something taps three times on your bedroom glass, keep the curtains closed. Never make eye contact.", "closed heavy window curtains at night with eerie pale handprint pressed against glass outside"),
        ("NIGHT 4 | 03:00 AM", "Night four, the witching hour. Static begins bleeding through every unplugged screen in the house.", "old CRT television glowing with static in pitch dark living room, creepy face faintly visible in static"),
        ("RULE #4 | HIDE UNDER COVER", "Rule number four. If footsteps stop right beside your bed, close your eyes immediately and pretend to be fast asleep.", "person hiding under blanket in dark bed while tall shadowy figure stands beside bedframe"),
        ("NIGHT 5 | 03:45 AM", "Night five. The air turns freezing cold. Your breath becomes visible in the dim red glow of the hallway.", "frost forming on dark indoor window glass, eerie red emergency light glowing down hallway"),
        ("RULE #5 | COUNT TO TEN SLOWLY", "Rule number five. If the lights flicker twice, close your eyes and count to ten. If you hear another voice counting with you, start over.", "flickering overhead hallway bulb casting harsh shadows on peeling wallpaper"),
        ("NIGHT 6 | 04:20 AM", "Night six. They know you have survived this far, and they are no longer trying to sound human.", "distorted tall silhouette standing at the bottom of dark wooden staircase looking up"),
        ("RULE #6 | STAY IN THE LIGHT", "Rule number six. Keep a single flashlight within reach. If its beam turns red, drop it and run to the nearest closet.", "beam of flashlight illuminating dark basement stairs with glowing eyes in the darkness"),
        ("NIGHT 7 | 05:00 AM", "The final night. One hour remains until sunrise. Every rule you learned tonight will be tested at once.", "digital bedside clock reading 05:00 AM in glowing red numbers in pitch black room"),
        ("RULE #7 | SURVIVE UNTIL 06:00", "Rule number seven, the final rule. No matter what bangs on your door before six AM, never unlock it until sunlight hits the floor.", "bedroom door bending slightly inward from unseen force while faint dawn light creeps under door")
    ]
    scenes = []
    for i in range(num_scenes):
        item = base_rules[i % len(base_rules)]
        scenes.append({
            "scene": i + 1,
            "overlay": item[0],
            "narration": item[1],
            "visual": item[2]
        })
    return scenes

def generate_script(topic, num_scenes, out_dir):
    prompt = (
        f'Create a viral YouTube Analog Horror "Survive 7 Nights / 7 Rules" script about "{topic}" '
        f'with {num_scenes} short scenes. Return ONLY a JSON array: '
        f'[{{"scene":1,"overlay":"NIGHT 1 | 00:14 AM","narration":"...","visual":"..."}}]'
    )
    scenes = None
    try:
        encoded = urllib.parse.quote(prompt)
        resp = requests.get(f"https://pollinations.ai{encoded}?json=true", timeout=60)
        raw = resp.text.strip()
        match = re.search(r'\[.*\]', raw, re.DOTALL)
        if match:
            parsed = json.loads(match.group(0))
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
    url = f"https://pollinations.ai{encoded}?width=1280&height=720&nologo=true&seed={seed}"
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 5000:
                with open(img_path, "wb") as f:
                    f.write(r.content)
                return img_path
        except Exception:
            time.sleep(2)
    Image.new("RGB", (1280, 720), (12, 12, 18)).save(img_path)
    return img_path

async def make_tts(text, idx, out_dir, voice="en-US-ChristopherNeural"):
    audio_path = os.path.join(out_dir, f"voice_{idx:03d}.mp3")
    communicate = edge_tts.Communicate(text, voice, rate="-8%", pitch="-6Hz")
    await communicate.save(audio_path)
    return audio_path

def apply_vhs_and_overlay(img_path, overlay_text, scene_num, out_dir):
    img = Image.open(img_path).convert("RGB").resize((1280, 720))
    img = ImageEnhance.Contrast(img).enhance(1.25)
    img = ImageEnhance.Brightness(img).enhance(0.85)

    arr = np.array(img, dtype=np.int16)
    arr[::3, :, :] -= 22
    noise = np.random.randint(-12, 12, arr.shape, dtype=np.int16)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)

    draw = ImageDraw.Draw(img)
    try:
        font_big = ImageFont.truetype("arialbd.ttf", 34)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()

    draw.ellipse((45, 38, 65, 58), fill=(220, 20, 20))
    draw.text((75, 35), f"REC  |  CAM-0{scene_num % 4 + 1}", fill=(230, 230, 230), font=font_small)

    if overlay_text:
        draw.rectangle((40, 610, 1240, 680), fill=(0, 0, 0))
        draw.text((60, 625), overlay_text.upper(), fill=(255, 60, 60), font=font_big)

    out_path = os.path.join(out_dir, f"frame_{scene_num:03d}.png")
    img.save(out_path)
    return out_path

def main():
    topic = ask_topic_only()
    if not topic:
        return

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_dir = os.path.dirname(os.path.abspath(__file__)) if not getattr(os.sys, 'frozen', False) else os.path.dirname(os.sys.executable)
    out_dir = os.path.join(base_dir, "VIDEOS", f"Horror_{run_id}")
    os.makedirs(out_dir, exist_ok=True)

    try:
        scenes = generate_script(topic, num_scenes=40, out_dir=out_dir)
        clips = []

        for i, sc in enumerate(scenes, 1):
            raw_img = download_image(sc.get("visual", "dark creepy hallway"), i, out_dir)
            styled_img = apply_vhs_and_overlay(raw_img, sc.get("overlay", ""), i, out_dir)
            audio_file = asyncio.run(make_tts(sc.get("narration", "..."), i, out_dir))

            audio = AudioFileClip(audio_file)
            dur = max(audio.duration + 0.4, 5.0)

            clip = (
                ImageClip(styled_img)
                .with_duration(dur)
                .resized(lambda t: 1.0 + 0.06 * (t / dur))
                .with_position(("center", "center"))
                .with_audio(audio)
            )
            clips.append(clip)

        final = concatenate_videoclips(clips, method="compose")
        final_path = os.path.join(out_dir, "FINAL_VIRAL_HORROR.mp4")
        final.write_videofile(final_path, fps=24, codec="libx264", audio_codec="aac")

        subprocess.Popen(f'explorer "{out_dir}"')
    except Exception as e:
        with open(os.path.join(out_dir, "error.txt"), "w", encoding="utf-8") as f:
            f.write(str(e))
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Xatolik", f"Jarayonda xato chiqdi:\n{e}")
        root.destroy()

if __name__ == "__main__":
    main()
