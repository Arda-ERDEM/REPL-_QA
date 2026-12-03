#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kara Kutu (251478104-kara-kutu) · Özgün Sesli Kokpit HUD Klip Üreticisi.

15 acil durum / güvenlik klibini + 1 sesli ATC radar bekleme döngüsünü (`WAIT_LOOP.mp4`):
  1) `edge-tts` sinirsel Türkçe pilot/aviyonik seslendirmesi (`tr-TR-AhmetNeural` & `tr-TR-EmelNeural`),
  2) Kokpit Master Warning / Caution ikaz tonları + VHF telsiz filtrelemesi,
  3) Canlı hareketli PFD (Yapay Ufuk, Sürat/İrtifa şeritleri, Ses Osiloskopu, QRH Checklist) kareleriyle
H.264 + AAC `.mp4` (`faststart`) olarak üretir.
"""

from __future__ import annotations

import asyncio
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.catalog import CLIPS  # noqa: E402

CLIPS_DIR = ROOT_DIR / "clips"
SAMPLE_RATE = 24000
WIDTH, HEIGHT = 854, 480
FPS = 15


def load_font(size: int, mono: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/consolab.ttf", "C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/lucon.ttf"]
        if mono
        else ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arialbd.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_XS = load_font(12, mono=True)
FONT_SM = load_font(14, mono=True)
FONT_MD = load_font(17, mono=True)
FONT_LG = load_font(22, mono=True)
FONT_TITLE = load_font(20, mono=False)


def synth_alert_chime(severity: str) -> np.ndarray:
    """Kokpit ikaz sesini (Master Warning / Caution / Sterile) üretir."""
    dur = 0.52
    t = np.linspace(0.0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    env = np.minimum(1.0, t / 0.015) * np.minimum(1.0, (dur - t) / 0.04)
    if severity == "warning":
        # Çift darbeli acil kokpit uyarı tonu (880 Hz -> 1320 Hz)
        tone = np.where(t < 0.24, np.sin(2 * np.pi * 880 * t), np.sin(2 * np.pi * 1318.5 * t))
        pulse = np.where((t > 0.22) & (t < 0.26), 0.0, 1.0)
        sig = 0.34 * tone * pulse * env
    elif severity == "caution":
        # Boeing/Airbus tarzı kehribar C5-G4 uyarısı
        sig = 0.30 * (0.65 * np.sin(2 * np.pi * 523.25 * t) + 0.35 * np.sin(2 * np.pi * 783.99 * t)) * np.exp(-2.8 * t)
    else:
        # Steril kokpit çift telsiz klik + onay tonu
        sig = 0.28 * np.sin(2 * np.pi * 1046.5 * t) * np.exp(-5.0 * t)
    return sig.astype(np.float32)


def radio_filter(pcm: np.ndarray) -> np.ndarray:
    """VHF kokpit telsizi sıcaklığı ve hafif tepe sınırlaması uygular."""
    if len(pcm) < 8:
        return pcm
    # Basit birinci derece yüksek geçiren fark + yumuşak doygunluk
    hp = np.empty_like(pcm)
    hp[0] = pcm[0]
    hp[1:] = pcm[1:] - 0.55 * pcm[:-1]
    # Hafif hareketli ortalama ile aşırı tizleri yumuşat
    kernel = np.array([0.2, 0.6, 0.2], dtype=np.float32)
    band = np.convolve(hp, kernel, mode="same")
    rng = np.random.default_rng(42)
    hiss = rng.normal(0.0, 0.0045, size=len(band)).astype(np.float32)
    mixed = np.tanh(band * 1.45) * 0.82 + hiss
    return np.clip(mixed, -0.96, 0.96).astype(np.float32)


def write_wav(path: Path, pcm: np.ndarray) -> None:
    pcm16 = np.clip(pcm * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())


async def synthesize_tts_pcm(text: str, voice: str, ffmpeg_exe: str, tmp_dir: Path, name: str) -> np.ndarray:
    last_err: Exception | None = None
    for attempt in range(1, 5):
        mp3_path = tmp_dir / f"{name}_try{attempt}.mp3"
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate="+5%")
            await comm.save(str(mp3_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 512:
                proc = subprocess.run(
                    [ffmpeg_exe, "-nostdin", "-i", str(mp3_path), "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "-"],
                    capture_output=True,
                    check=True,
                )
                raw = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
                if len(raw) > SAMPLE_RATE // 2:
                    return radio_filter(raw)
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(0.75 * attempt)
    raise RuntimeError(f"TTS sentezlenemedi ({name}): {last_err}")


def wrap_lines(text: str, max_chars: int = 58) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_Emergency_frame(clip: dict, idx: int, total_frames: int, env_val: float) -> bytes:
    prog = idx / max(1, total_frames - 1)
    sev = clip["severity"]
    if sev == "warning":
        accent = (255, 72, 72)
        badge_bg = (90, 14, 18) if (idx // 5) % 2 == 0 else (48, 10, 14)
    elif sev == "caution":
        accent = (255, 190, 46)
        badge_bg = (82, 54, 8)
    else:
        accent = (64, 212, 255)
        badge_bg = (12, 52, 74)

    hud_green = (58, 242, 154)
    bg = (7, 13, 22)
    img = Image.new("RGB", (WIDTH, HEIGHT), bg)
    d = ImageDraw.Draw(img)

    # Üst kokpit uyarı bandı
    d.rectangle([0, 0, WIDTH, 54], fill=(12, 20, 34))
    d.line([0, 54, WIDTH, 54], fill=accent, width=2)
    d.rounded_rectangle([16, 10, 290, 44], radius=6, fill=badge_bg, outline=accent, width=2)
    d.text((28, 17), clip["alert_code"], font=FONT_MD, fill=accent)
    d.text((308, 16), clip["title"][:44], font=FONT_TITLE, fill=(235, 244, 255))
    d.text((WIDTH - 165, 18), f"ID:{clip['clip_id'][:14]}", font=FONT_XS, fill=(148, 175, 205))

    # Sol panel: Yapay Ufuk (Primary Flight Display - PFD)
    pfd_box = (22, 72, 372, 342)
    cx, cy = (pfd_box[0] + pfd_box[2]) // 2, (pfd_box[1] + pfd_box[3]) // 2
    hud = clip["hud"]
    pitch = hud["pitch_start"] + (hud["pitch_end"] - hud["pitch_start"]) * prog
    roll = hud["roll"] * math.cos(prog * math.pi * 1.5)
    ias = int(round(hud["ias_start"] + (hud["ias_end"] - hud["ias_start"]) * prog))
    alt = int(round(hud["alt_start"] + (hud["alt_end"] - hud["alt_start"]) * prog))

    # Gökyüzü ve yer ayrımı
    horizon_y = int(cy + pitch * 4.6)
    horizon_y = max(pfd_box[1] + 24, min(pfd_box[3] - 24, horizon_y))
    d.rectangle([pfd_box[0], pfd_box[1], pfd_box[2], horizon_y], fill=(14, 58, 108))
    d.rectangle([pfd_box[0], horizon_y, pfd_box[2], pfd_box[3]], fill=(74, 46, 24))
    dy_roll = int(math.tan(math.radians(roll)) * 140)
    d.line([pfd_box[0], horizon_y - dy_roll, pfd_box[2], horizon_y + dy_roll], fill=(245, 250, 255), width=2)

    # Yunuslama merdiveni (Pitch Ladder)
    for deg in (-10, -5, 5, 10, 15):
        ly = int(horizon_y - deg * 4.6)
        if pfd_box[1] + 18 < ly < pfd_box[3] - 18:
            d.line([cx - 36, ly, cx + 36, ly], fill=hud_green, width=1)
            d.text((cx + 42, ly - 6), f"{deg:+d}", font=FONT_XS, fill=hud_green)

    # Uçak sembolü (Sabit sarı/kehribar referans kanatlar)
    d.line([cx - 58, cy, cx - 18, cy], fill=(255, 214, 48), width=4)
    d.line([cx + 18, cy, cx + 58, cy], fill=(255, 214, 48), width=4)
    d.rectangle([cx - 4, cy - 4, cx + 4, cy + 4], outline=(255, 214, 48), width=2)
    d.rounded_rectangle(pfd_box, radius=10, outline=hud_green, width=2)

    # Hız (IAS) ve İrtifa (ALT) şerit kutuları
    d.rectangle([30, 82, 108, 114], fill=(6, 12, 20), outline=hud_green, width=1)
    d.text((36, 90), f"{ias:3d} KT", font=FONT_SM, fill=hud_green)
    d.rectangle([264, 82, 364, 114], fill=(6, 12, 20), outline=hud_green, width=1)
    d.text((270, 90), f"{alt:5d} FT", font=FONT_SM, fill=hud_green)
    d.rectangle([132, 304, 262, 332], fill=(6, 12, 20), outline=accent, width=1)
    d.text((140, 310), f"PITCH {pitch:+4.1f}°", font=FONT_XS, fill=accent)

    # Sağ panel: QRH Hafıza Maddeleri (Checklist) — kademeli aydınlatma
    d.rounded_rectangle([392, 72, WIDTH - 20, 342], radius=10, fill=(11, 20, 34), outline=(44, 72, 104), width=2)
    d.text((408, 84), "QRH MEMORY ITEMS / KOKPİT PROSEDÜRÜ", font=FONT_SM, fill=accent)
    d.line([408, 108, WIDTH - 36, 108], fill=(34, 56, 82), width=1)

    active_step = min(2, int(prog * 3.15))
    y_cursor = 120
    for s_idx, step_txt in enumerate(clip["checklist"]):
        done_or_active = s_idx <= active_step
        box_outline = hud_green if s_idx < active_step else (accent if s_idx == active_step else (45, 65, 88))
        box_fill = (14, 38, 34) if s_idx < active_step else ((36, 24, 22) if s_idx == active_step else (13, 22, 36))
        wrapped = wrap_lines(step_txt, max_chars=44)
        box_h = 22 + len(wrapped) * 18
        d.rounded_rectangle([406, y_cursor, WIDTH - 34, y_cursor + box_h], radius=6, fill=box_fill, outline=box_outline, width=1)
        prefix = "[OK]" if s_idx < active_step else ("[>>]" if s_idx == active_step else f"[0{s_idx + 1}]")
        p_col = hud_green if s_idx < active_step else (accent if done_or_active else (120, 140, 165))
        d.text((416, y_cursor + 8), prefix, font=FONT_XS, fill=p_col)
        for l_i, line in enumerate(wrapped):
            txt_col = (240, 248, 255) if done_or_active else (132, 152, 175)
            d.text((456, y_cursor + 7 + l_i * 18), line, font=FONT_XS, fill=txt_col)
        y_cursor += box_h + 10

    # Alt panel: Canlı VHF Ses Dalga Formu & Transkript Önizleme
    d.rounded_rectangle([22, 356, WIDTH - 20, HEIGHT - 16], radius=10, fill=(10, 18, 30), outline=(36, 62, 92), width=1)
    d.text((36, 366), "VHF CVR VOICE", font=FONT_XS, fill=hud_green)

    # 24 çubuklu canlı ses osiloskopu
    bars_x0 = 36
    for b in range(24):
        wave_mod = 0.35 + 0.65 * abs(math.sin(idx * 0.55 + b * 0.48))
        bh = int(4 + min(42, env_val * 68.0 * wave_mod))
        bx = bars_x0 + b * 7
        by_mid = 418
        col = accent if bh > 22 else hud_green
        d.rectangle([bx, by_mid - bh // 2, bx + 4, by_mid + bh // 2], fill=col)

    tr_lines = wrap_lines(clip["transcript"], max_chars=66)
    for l_i, line in enumerate(tr_lines[:3]):
        d.text((220, 372 + l_i * 22), line, font=FONT_SM, fill=(224, 236, 250))

    return img.tobytes()


def draw_wait_loop_frame(idx: int, total_frames: int, ping_env: float) -> bytes:
    prog = idx / total_frames
    angle = prog * 2.0 * math.pi
    hud_green = (58, 242, 154)
    cyan = (64, 212, 255)
    img = Image.new("RGB", (WIDTH, HEIGHT), (6, 12, 20))
    d = ImageDraw.Draw(img)

    # Üst durum çubuğu
    d.rectangle([0, 0, WIDTH, 50], fill=(10, 18, 30))
    d.line([0, 50, WIDTH, 50], fill=hud_green, width=2)
    blink = (idx // 8) % 2 == 0
    dot_col = hud_green if blink else (22, 92, 62)
    d.ellipse([20, 17, 34, 31], fill=dot_col)
    d.text((44, 15), "STERILE COCKPIT · KARA KUTU TELEMETRİ DİNLEMEDE", font=FONT_MD, fill=hud_green)
    d.text((WIDTH - 205, 17), "ATC 121.500 MHz ACTIVE", font=FONT_XS, fill=cyan)

    # Sol Dairesel Radar Ekranı
    rcx, rcy, rr = 225, 258, 155
    for ring_r in (45, 90, 135, rr):
        d.ellipse([rcx - ring_r, rcy - ring_r, rcx + ring_r, rcy + ring_r], outline=(22, 66, 52), width=1)
    d.line([rcx - rr, rcy, rcx + rr, rcy], fill=(22, 66, 52), width=1)
    d.line([rcx, rcy - rr, rcx, rcy + rr], fill=(22, 66, 52), width=1)

    # Radar süpürme izi (trail)
    for trail in range(18):
        ta = angle - trail * 0.045
        tx = rcx + int(math.cos(ta) * rr)
        ty = rcy + int(math.sin(ta) * rr)
        alpha_g = max(25, 235 - trail * 11)
        d.line([rcx, rcy, tx, ty], fill=(18, alpha_g, int(alpha_g * 0.62)), width=2)

    # Sabit trafik sembolleri (TCAS elmasları)
    targets = [(75, -55, "+08"), (-88, 42, "-12"), (42, 96, "00")]
    for dx, dy, tag in targets:
        px, py = rcx + dx, rcy + dy
        d.polygon([(px, py - 6), (px + 6, py), (px, py + 6), (px - 6, py)], outline=cyan)
        d.text((px + 9, py - 7), tag, font=FONT_XS, fill=cyan)

    # Sağ Telemetri Bekleme Özeti
    d.rounded_rectangle([425, 82, WIDTH - 28, 418], radius=10, fill=(10, 19, 32), outline=(32, 72, 92), width=2)
    d.text((445, 100), "FLIGHT DATA RECORDER · STANDBY", font=FONT_MD, fill=cyan)
    d.line([445, 128, WIDTH - 48, 128], fill=(28, 56, 78), width=1)

    metrics = [
        ("CRUISE ALTITUDE", "FL340 (34,000 FT)"),
        ("INDICATED AIRSPEED", "280 KT / MACH 0.78"),
        ("CABIN PRESSURE", "6,800 FT · NORM"),
        ("ENG 1 / ENG 2 N1", "84.2%  |  84.2%"),
        ("JEV SYSTEM-1 ROUTER", "HAZIR (< 5 ms HEDEF)"),
    ]
    for m_i, (k, v) in enumerate(metrics):
        my = 144 + m_i * 42
        d.text((445, my), k, font=FONT_XS, fill=(138, 168, 198))
        d.text((635, my - 1), v, font=FONT_SM, fill=hud_green)

    # Sonar ses halkası göstergesi
    d.text((445, 366), "VHF SQUELCH & RADAR PING:", font=FONT_XS, fill=cyan)
    bar_w = int(40 + ping_env * 280)
    d.rounded_rectangle([445, 386, 445 + min(340, bar_w), 402], radius=4, fill=hud_green)

    return img.tobytes()


def encode_video(out_path: Path, wav_path: Path, frame_iter, total_frames: int, ffmpeg_exe: str) -> None:
    cmd = [
        ffmpeg_exe,
        "-y",
        "-nostdin",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "25",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "96k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    for raw_frame in frame_iter(total_frames):
        proc.stdin.write(raw_frame)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg hatası ({out_path.name}): {err[-400:]}")


def build_wait_loop(ffmpeg_exe: str, tmp_dir: Path) -> None:
    dur = 6.0
    n_samples = int(SAMPLE_RATE * dur)
    t = np.linspace(0.0, dur, n_samples, endpoint=False)
    # Yumuşak kokpit havalandırma uğultusu + her 2.0 sn'de temiz radar sonar pini
    hum = 0.045 * np.sin(2 * np.pi * 110.0 * t) + 0.025 * np.sin(2 * np.pi * 220.0 * t)
    pings = np.zeros_like(t)
    for p_t in (0.25, 2.25, 4.25):
        mask = t >= p_t
        dt = np.maximum(0.0, t - p_t)
        pings += mask * 0.22 * np.sin(2 * np.pi * 1046.5 * dt) * np.exp(-9.5 * dt)
    rng = np.random.default_rng(7)
    squelch = rng.normal(0.0, 0.006, size=n_samples)
    pcm = np.clip(hum + pings + squelch, -0.9, 0.9).astype(np.float32)

    wav_path = tmp_dir / "WAIT_LOOP.wav"
    write_wav(wav_path, pcm)
    total_frames = int(dur * FPS)
    samples_per_frame = max(1, n_samples // total_frames)

    def frames(n_f: int):
        for i in range(n_f):
            seg = pcm[i * samples_per_frame : (i + 1) * samples_per_frame]
            env = float(np.sqrt(np.mean(seg * seg))) * 4.5 if len(seg) else 0.1
            yield draw_wait_loop_frame(i, n_f, min(1.0, env))

    encode_video(CLIPS_DIR / "WAIT_LOOP.mp4", wav_path, frames, total_frames, ffmpeg_exe)


async def main() -> None:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"[1/3] FFmpeg hazır: {ffmpeg_exe}")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp_str:
        tmp_dir = Path(tmp_str)
        print("[2/3] WAIT_LOOP.mp4 (sesli ATC radar döngüsü) üretiliyor...")
        build_wait_loop(ffmpeg_exe, tmp_dir)

        print(f"[3/3] {len(CLIPS)} adet sesli kokpit acil durum klibi sentezleniyor...")
        tts_results: list[tuple[dict, np.ndarray]] = []
        for c in CLIPS:
            voice_pcm = await synthesize_tts_pcm(
                c["transcript"], c["voice"], ffmpeg_exe, tmp_dir, c["clip_id"]
            )
            tts_results.append((c, voice_pcm))
            await asyncio.sleep(0.18)

        for idx, (clip, voice_pcm) in enumerate(tts_results, start=1):
            chime = synth_alert_chime(clip["severity"])
            pad_mid = np.zeros(int(SAMPLE_RATE * 0.12), dtype=np.float32)
            pad_tail = np.zeros(int(SAMPLE_RATE * 0.35), dtype=np.float32)
            full_pcm = np.concatenate([chime, pad_mid, voice_pcm, pad_tail])

            wav_path = tmp_dir / f"{clip['clip_id']}.wav"
            write_wav(wav_path, full_pcm)

            dur = len(full_pcm) / SAMPLE_RATE
            total_frames = max(int(math.ceil(dur * FPS)), FPS * 4)
            spf = max(1, len(full_pcm) // total_frames)

            def make_frames(n_f: int, audio_arr: np.ndarray = full_pcm, clip_ref: dict = clip, step: int = spf):
                for f_i in range(n_f):
                    chunk = audio_arr[f_i * step : (f_i + 1) * step]
                    rms = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0.02
                    yield draw_Emergency_frame(clip_ref, f_i, n_f, rms)

            out_mp4 = CLIPS_DIR / f"{clip['clip_id']}.mp4"
            encode_video(out_mp4, wav_path, make_frames, total_frames, ffmpeg_exe)
            kb = out_mp4.stat().st_size / 1024.0
            print(f"  [{idx:02d}/{len(CLIPS)}] {out_mp4.name} ({dur:.1f} sn, {kb:.0f} KB)")

    print("Tüm klipler başarıyla üretildi!")


if __name__ == "__main__":
    asyncio.run(main())
