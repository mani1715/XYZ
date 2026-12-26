"""Build the application's silent local scene loops from the originals listed in MEDIA.md."""

import argparse
from pathlib import Path
import subprocess

# Output name, Pexels ID, start, seconds, crop and scale, loop method.
SCENES = [
    ("ultrasound", 7089948, 2.6, 5, "crop=1050:1200:1090:406,scale=910:1040:flags=lanczos", "return"),
    ("maternity", 33126110, 0.2, 6, "scale=918:-2:flags=lanczos,crop=918:1350:0:0", "return"),
    ("nursery", 6391719, 0.1, 9, "scale=-2:1320:flags=lanczos,crop=960:1320:iw*0.505-480:0", "dissolve"),
    ("doctor-scene", 6849030, 0.1, 5.5, "scale=1024:576:flags=lanczos", "return"),
    ("admin-scene", 5030431, 4.85, 6, "scale=1024:576:flags=lanczos,hflip", "dissolve"),
]


def prepare(source, ffmpeg, name, number, start, seconds, size, method):
    def convert(*args):
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

    prefix = f"[0:v]fps=24,{size},format=yuv420p,setsar=1,split[a][b];"
    if method == "return":
        # Move slowly through the scene and back, avoiding a jump in camera position.
        loop = (f"[b]trim=start_frame=1:end_frame={int(seconds*24)-1},reverse,setpts=PTS-STARTPTS[back];"
                "[a][back]concat=n=2:v=1:a=0[out]")
    else:
        # Join the end to the first second, leaving consecutive frames at the loop boundary.
        loop = ("[a]trim=start=1,setpts=PTS-STARTPTS[body];"
                "[b]trim=end=1,setpts=PTS-STARTPTS[tail];"
                f"[body][tail]xfade=duration=1:offset={seconds-2},format=yuv420p[out]")
    path = Path("static") / name
    convert("-threads", "3", "-ss", str(start), "-t", str(seconds), "-i", source / f"{number}.mp4",
            "-filter_complex_threads", "3", "-filter_complex", prefix + loop, "-map", "[out]",
            "-an", "-map_metadata", "-1", "-c:v", "libvpx-vp9", "-row-mt", "1", "-threads", "4",
            "-cpu-used", "4", "-crf", "31", "-b:v", "0", "-g", "48", "-r", "24", path.with_suffix(".webm"))
    convert("-i", path.with_suffix(".webm"), "-frames:v", "1", "-quality", "88", path.with_suffix(".webp"))
    print(name, path.with_suffix(".webm").stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Folder containing the five <Pexels ID>.mp4 files")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    for scene in SCENES:
        prepare(args.source, args.ffmpeg, *scene)



