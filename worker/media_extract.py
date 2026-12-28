"""Cross-platform (Linux GitHub Actions + Windows) MP4 download, single-pass FFmpeg, Pillow HEX colors & contact sheet."""

from __future__ import annotations

import colorsys
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont


def find_ffmpeg() -> tuple[Path, Path]:
    ff = shutil.which("ffmpeg")
    fp = shutil.which("ffprobe")
    if ff and fp:
        return Path(ff), Path(fp)
    # Windows WinGet fallback
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pkg = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if pkg.is_dir():
            m = sorted(pkg.rglob("ffmpeg.exe"), reverse=True)
            if m:
                return m[0], m[0].with_name("ffprobe.exe")
    raise FileNotFoundError("ffmpeg/ffprobe nicht im PATH gefunden.")


def find_ytdlp() -> Path:
    hit = shutil.which("yt-dlp")
    if hit:
        return Path(hit)
    for name in ("yt-dlp", "yt-dlp.exe"):
        cand = Path(sys.executable).resolve().parent / name
        if cand.is_file():
            return cand
    raise FileNotFoundError("yt-dlp nicht gefunden.")


def download_video(
    *,
    url: str,
    platform: str,
    video_id: str,
    download_url: str = "",
    dest_dir: Path,
) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", f"{platform}_{video_id}")[:80]
    target = dest_dir / f"{safe_id}.mp4"
    if target.is_file() and target.stat().st_size > 20_000:
        return target

    # 1. Try direct Apify download URL first (especially reliable in GitHub Actions datacenters!)
    if download_url and download_url.startswith("http"):
        try:
            r = requests.get(
                download_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                timeout=60,
                stream=True,
            )
            ctype = (r.headers.get("Content-Type") or "").lower()
            if r.ok and ("video" in ctype or "octet-stream" in ctype or download_url.lower().endswith(".mp4")):
                tmp = target.with_suffix(".part")
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(chunk_size=131072):
                        if chunk:
                            f.write(chunk)
                if tmp.stat().st_size > 25_000:
                    tmp.replace(target)
                    return target
                tmp.unlink(missing_ok=True)
        except Exception:
            pass

    if not url:
        raise ValueError(f"Keine Download-URL für {safe_id}")

    ytdlp = find_ytdlp()
    ffmpeg, _ = find_ffmpeg()
    out_tpl = str(dest_dir / f"{safe_id}.%(ext)s")
    node_bin = shutil.which("node")
    js_args = ["--js-runtimes", f"node:{node_bin}"] if node_bin else []
    cmd = [
        str(ytdlp),
        *js_args,
        "--no-playlist",
        "--ffmpeg-location",
        str(ffmpeg.parent),
        "-f",
        "bv*[ext=mp4][height<=1080]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format",
        "mp4",
        "-o",
        out_tpl,
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not target.is_file():
        alt = next((p for p in dest_dir.glob(f"{safe_id}.*") if p.suffix.lower() in {".mp4", ".webm", ".mkv"}), None)
        if alt and alt.is_file():
            if alt != target:
                subprocess.run(
                    [str(ffmpeg), "-y", "-i", str(alt), "-c:v", "libx264", "-c:a", "aac", str(target)],
                    capture_output=True,
                    timeout=120,
                )
            if target.is_file():
                return target
        raise RuntimeError(f"Download fehlgeschlagen für {url}: {(proc.stderr or proc.stdout or '')[-300:]}")
    return target


def _probe_video(ffprobe: Path, video_path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        [str(ffprobe), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    proc.check_returncode()
    data = json.loads(proc.stdout)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = data.get("format", {})

    fps = 0.0
    rfr = str(vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0/1")
    if "/" in rfr:
        num, den = rfr.split("/", 1)
        try:
            fps = round(float(num) / max(float(den), 1.0), 2)
        except ValueError:
            fps = 0.0

    dur = float(fmt.get("duration") or vstream.get("duration") or 0.0)
    return {
        "width": int(vstream.get("width") or 0),
        "height": int(vstream.get("height") or 0),
        "fps": fps,
        "duration_sec": round(dur, 3),
        "video_codec": str(vstream.get("codec_name") or ""),
        "audio_codec": str(astream.get("codec_name") or ""),
        "size_bytes": video_path.stat().st_size,
    }


def _scan_audio_and_cuts(ffmpeg: Path, video_path: Path, threshold: float = 0.28) -> tuple[float | None, float | None, list[float]]:
    proc = subprocess.run(
        [
            str(ffmpeg),
            "-i",
            str(video_path),
            "-vf",
            f"scale=320:-2,select='gt(scene,{threshold})',showinfo",
            "-af",
            "volumedetect",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    txt = proc.stderr or ""
    m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", txt)
    m_max = re.search(r"max_volume:\s*([-\d.]+)\s*dB", txt)
    mean_db = float(m_mean.group(1)) if m_mean else None
    max_db = float(m_max.group(1)) if m_max else None

    raw_times = [float(m.group(1)) for m in re.finditer(r"pts_time:([\d.]+)", txt)]
    cuts: list[float] = []
    for t in sorted(raw_times):
        if t < 0.35:
            continue
        if not cuts or (t - cuts[-1]) >= 0.45:
            cuts.append(round(t, 2))
    return mean_db, max_db, cuts


def _dominant_colors_from_image(img: Image.Image, n_colors: int = 4) -> tuple[list[str], float, float]:
    small = img.convert("RGB").resize((120, 213))
    pixels = list(small.getdata())
    s_vals, v_vals = [], []
    for r, g, b in pixels[::4]:
        _, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        s_vals.append(s)
        v_vals.append(v)
    avg_sat = round(sum(s_vals) / max(len(s_vals), 1), 3)
    avg_val = round(sum(v_vals) / max(len(v_vals), 1), 3)

    q = small.quantize(colors=max(n_colors * 2, 10), method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette() or []
    counts = Counter(q.getdata()).most_common()
    hexes: list[str] = []
    for idx, _ in counts:
        r, g, b = pal[idx * 3 : idx * 3 + 3]
        hx = f"#{r:02X}{g:02X}{b:02X}"
        if hx not in hexes:
            hexes.append(hx)
        if len(hexes) >= n_colors:
            break
    return hexes, avg_sat, avg_val


def _extract_frame(ffmpeg: Path, video_path: Path, ts: float, out_path: Path) -> bool:
    proc = subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-ss",
            f"{max(ts, 0.0):.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_path),
            "-loglevel",
            "error",
        ],
        capture_output=True,
        timeout=30,
    )
    return proc.returncode == 0 and out_path.is_file()


def _load_font(size: int = 16) -> Any:
    for cand in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _build_contact_sheet(tiles: list[dict[str, Any]], out_path: Path, cols: int = 4) -> None:
    if not tiles:
        return
    tile_w, tile_h = 240, 426
    bar_h = 30
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tile_w, rows * (tile_h + bar_h)), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)
    font = _load_font(15)

    for idx, item in enumerate(tiles):
        r, c = divmod(idx, cols)
        x0, y0 = c * tile_w, r * (tile_h + bar_h)
        try:
            im = Image.open(item["path"]).convert("RGB")
            im.thumbnail((tile_w, tile_h))
            bg = Image.new("RGB", (tile_w, tile_h), (12, 14, 18))
            bg.paste(im, ((tile_w - im.width) // 2, (tile_h - im.height) // 2))
            sheet.paste(bg, (x0, y0))
        except Exception:
            pass
        label = f"#{idx + 1:02d} {item['ts']:.1f}s"
        draw.rectangle([x0 + 6, y0 + 6, x0 + 116, y0 + 28], fill=(0, 0, 0))
        draw.text((x0 + 10, y0 + 8), label, fill=(255, 255, 255), font=font)
        swatches = item.get("colors_hex") or []
        sw_w = tile_w // max(len(swatches), 1)
        for si, hx in enumerate(swatches[:4]):
            try:
                rgb = tuple(int(hx[j : j + 2], 16) for j in (1, 3, 5))
                draw.rectangle([x0 + si * sw_w, y0 + tile_h, x0 + (si + 1) * sw_w, y0 + tile_h + bar_h], fill=rgb)
            except Exception:
                pass
    sheet.save(out_path, optimize=True)


def build_analysis_proxy(video_path: Path, out_dir: Path, duration_sec: float = 0.0) -> Path:
    ffmpeg, _ = find_ffmpeg()
    fps_target = "1" if duration_sec > 90.0 else "2"
    proxy = out_dir / f"proxy_360p_{fps_target}fps.mp4"
    if proxy.is_file() and proxy.stat().st_size > 15_000:
        return proxy
    proc = subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-i",
            str(video_path),
            "-vf",
            "scale='min(360,iw)':-2",
            "-r",
            fps_target,
            "-c:v",
            "libx264",
            "-crf",
            "30",
            "-preset",
            "ultrafast",
            "-c:a",
            "aac",
            "-ac",
            "1",
            "-b:a",
            "64k",
            str(proxy),
            "-loglevel",
            "error",
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    return proxy if proc.returncode == 0 and proxy.is_file() and proxy.stat().st_size > 15_000 else video_path


def extract_media_metrics(video_path: Path, out_dir: Path, max_keyframes: int = 8) -> dict[str, Any]:
    ffmpeg, ffprobe = find_ffmpeg()
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    probe = _probe_video(ffprobe, video_path)
    dur = max(probe["duration_sec"], 0.1)
    mean_db, max_db, cuts = _scan_audio_and_cuts(ffmpeg, video_path, threshold=0.28)
    cuts_per_min = round((len(cuts) / dur) * 60.0, 1) if dur > 0 else 0.0

    boundaries = [0.0] + [c for c in cuts if c < dur - 0.3] + [dur]
    windows = [(boundaries[i], boundaries[i + 1]) for i in range(len(boundaries) - 1) if boundaries[i + 1] - boundaries[i] >= 0.2]

    if len(windows) < 5:
        n_samp = min(max_keyframes, max(int(dur // 6), 6))
        step = dur / max(n_samp, 1)
        sample_ts = [round(min(i * step + 0.4, max(dur - 0.25, 0.0)), 2) for i in range(n_samp)]
        end_ts = [round(max(t - 0.2, 0.0), 2) for t in sample_ts[1:]] + [round(max(dur - 0.2, 0.0), 2)]
    else:
        n_samp = min(len(windows), max_keyframes)
        idxs = sorted(set(round(i * (len(windows) - 1) / max(n_samp - 1, 1)) for i in range(n_samp)))
        sample_ts = [round(min(windows[i][0] + min(0.35, (windows[i][1] - windows[i][0]) * 0.25), max(dur - 0.2, 0.0)), 2) for i in idxs]
        end_ts = [round(max(windows[i][1] - 0.15, windows[i][0]), 2) for i in idxs]

    def _slot(slot: tuple[int, float, float]) -> dict[str, Any] | None:
        idx, ts, ef_ts = slot
        kf_path = frames_dir / f"scene_{idx:02d}_{ts:05.1f}s.jpg"
        if not _extract_frame(ffmpeg, video_path, ts, kf_path):
            return None
        with Image.open(kf_path) as im:
            hexes, sat, val = _dominant_colors_from_image(im, n_colors=4)
        return {
            "scene_idx": idx,
            "ts": ts,
            "end_ts": ef_ts,
            "path": str(kf_path),
            "end_frame_path": "",
            "colors_hex": hexes,
            "saturation": sat,
            "brightness": val,
        }

    slots = [(i + 1, sample_ts[i], end_ts[i] if i < len(end_ts) else sample_ts[i]) for i in range(len(sample_ts))]
    with ThreadPoolExecutor(max_workers=4) as pool:
        keyframes = [k for k in pool.map(_slot, slots) if k is not None]

    all_color_votes: Counter[str] = Counter()
    sats, vals = [], []
    for kf in keyframes:
        for rank, hx in enumerate(kf["colors_hex"]):
            all_color_votes[hx] += max(4 - rank, 1)
        sats.append(kf["saturation"])
        vals.append(kf["brightness"])

    contact_sheet = out_dir / "contact_sheet.png"
    _build_contact_sheet(keyframes, contact_sheet, cols=4)

    return {
        "video_path": str(video_path),
        **probe,
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "scene_cuts_sec": cuts,
        "scene_cut_count": len(cuts),
        "cuts_per_minute": cuts_per_min,
        "dominant_colors_hex": [hx for hx, _ in all_color_votes.most_common(6)],
        "avg_saturation": round(sum(sats) / max(len(sats), 1), 3),
        "avg_brightness": round(sum(vals) / max(len(vals), 1), 3),
        "keyframe_count": len(keyframes),
        "keyframes": keyframes,
        "contact_sheet_path": str(contact_sheet) if contact_sheet.is_file() else "",
    }
