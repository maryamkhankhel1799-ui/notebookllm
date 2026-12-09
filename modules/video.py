"""Build the Video Overview: slide images + narration + MP4."""
import io
import os
import subprocess
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1280, 720
THEMES = [("#6C5CE7", "#A29BFE"), ("#0984E3", "#74B9FF"), ("#00B894", "#55EFC4"),
          ("#E17055", "#FAB1A0"), ("#D63031", "#FF7675")]


def _font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default(size=size)


def render_slide(title, bullets, number, total):
    """Draw one slide and return PNG bytes."""
    main, light = THEMES[(number - 1) % len(THEMES)]
    image = Image.new("RGB", (WIDTH, HEIGHT), main)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((50, 50, WIDTH - 50, HEIGHT - 50), radius=36, fill="white")
    draw.rounded_rectangle((50, 50, 70, HEIGHT - 50), radius=10, fill=light)

    y = 90
    for line in textwrap.wrap(title, 32)[:2]:
        draw.text((110, y), line, font=_font(52, True), fill=main)
        y += 66
    y += 20
    for bullet in bullets:
        for i, line in enumerate(textwrap.wrap(bullet[:150], 56)[:3]):
            if i == 0:
                draw.ellipse((112, y + 14, 128, y + 30), fill=main)
            draw.text((150, y), line, font=_font(34), fill="#2D3436")
            y += 46
        y += 14
        if y > HEIGHT - 120:
            break
    draw.text((WIDTH - 200, HEIGHT - 100), f"{number} / {total}", font=_font(26), fill="#636E72")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def make_audio(text):
    """Turn narration text into MP3 bytes with Google Text-to-Speech (needs internet)."""
    from gtts import gTTS

    buffer = io.BytesIO()
    gTTS(text=text, lang="en").write_to_fp(buffer)
    return buffer.getvalue()


def build_video(pngs, audios):
    """Join slide images and narration into one MP4 and return its bytes."""
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, (png, mp3) in enumerate(zip(pngs, audios)):
            image_path, audio_path, out = (os.path.join(tmp, f"s{i}.png"),
                                           os.path.join(tmp, f"s{i}.mp3"),
                                           os.path.join(tmp, f"s{i}.mp4"))
            with open(image_path, "wb") as f:
                f.write(png)
            with open(audio_path, "wb") as f:
                f.write(mp3)
            subprocess.run([ffmpeg, "-y", "-loop", "1", "-i", image_path, "-i", audio_path,
                            "-c:v", "libx264", "-tune", "stillimage", "-r", "25", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                            "-shortest", out], check=True, capture_output=True)
            parts.append(out)
        listing = os.path.join(tmp, "list.txt")
        with open(listing, "w") as f:
            f.write("\n".join(f"file '{p}'" for p in parts))
        final = os.path.join(tmp, "final.mp4")
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", listing,
                        "-c", "copy", "-movflags", "+faststart", final],
                       check=True, capture_output=True)
        with open(final, "rb") as f:
            return f.read()
