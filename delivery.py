"""Fit a completed RelayVSR file to a delivery canvas without changing its clock."""
import shutil
import subprocess
from pathlib import Path


def fit_video(source, destination, width, height, fit="crop"):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if not source.is_file():
        raise ValueError("RelayVSR output file does not exist: " + str(source))
    if source == destination or destination.exists():
        raise ValueError("Delivery must use a new output file")
    if width < 2 or height < 2 or width % 2 or height % 2:
        raise ValueError("Delivery dimensions must be positive even integers")
    if fit not in ("crop", "pad"):
        raise ValueError("Choose crop or pad")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError as error:
            raise RuntimeError("Install ffmpeg or imageio-ffmpeg for delivery resizing") from error
    if fit == "crop":
        filters = f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},setsar=1"
    else:
        filters = f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
    command = [ffmpeg, "-v", "error", "-n", "-i", str(source), "-map", "0:v:0", "-map", "0:a?",
               "-vf", filters, "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
               "-c:a", "copy", "-movflags", "+faststart", str(destination)]
    subprocess.run(command, check=True, capture_output=True)
    return str(destination)
