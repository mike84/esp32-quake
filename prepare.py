"""Fetch the locked hardware support and generate an ESP-IDF project."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

REV = "2a8aa0717eb95d573542c16a35d4150366a2a5af"
if not __debug__:
    raise SystemExit("Run without Python -O to enable the source checks")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--board", required=True, choices=["generic", "freenove"])
parser.add_argument("--pins", type=Path)
args = parser.parse_args()
if args.pins:
    args.pins = args.pins.resolve()
os.chdir(Path(__file__).resolve().parent)
platform = Path(os.environ.get("ARCADE_PLATFORM", ".deps/platform")).resolve()
if "ARCADE_PLATFORM" not in os.environ:
    if not (platform / ".git").is_dir():
        if platform.exists() and any(platform.iterdir()):
            raise SystemExit(f"Expected an empty directory at {platform}")
        subprocess.run(["git", "init", "-q", platform], check=True)
    git = ["git", "-C", platform]
    if subprocess.run(git + ["rev-parse", "--verify", "--quiet", "HEAD"], capture_output=True).returncode:
        subprocess.run(git + ["fetch", "--depth=1", "https://github.com/mike84/esp32-arcade-platform.git", REV], check=True)
        subprocess.run(git + ["checkout", "--detach", REV], check=True)
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != REV:
        raise SystemExit("Platform revision changed. Move .deps/platform aside and retry.")
sys.path.insert(0, str(platform))
import arcade

sys.path.insert(0, str(Path.cwd()))
from stage import stage

pins = arcade.board(args)
src = arcade.checkout("quake-src") / "QuakeESP32S3"
duke = arcade.checkout("duke3d-src") / "Duke3D-ESP32S3/main"
app = Path("build/app")
arcade.write(app / "partitions.csv", (platform / "partitions.csv").read_bytes())
defaults = (platform / "dn3d.defaults").read_text().replace("DATA_CACHE_64KB", "DATA_CACHE_32KB")
arcade.write(app / "sdkconfig.defaults", defaults + """
CONFIG_SPIRAM_ALLOW_BSS_SEG_EXTERNAL_MEMORY=y
CONFIG_FATFS_FAST_SEEK_BUFFER_SIZE=256
CONFIG_SPI_MASTER_ISR_IN_IRAM=n
CONFIG_ESP_TASK_WDT_EN=n
""")

# Use the same display and input path as the other native S3 ports.
# stage() replaces the minimal main component with Quake's own source list.
arcade.quake_display(pins, src / "main", app / "main", "quake")
arcade.build_board("quake", pins, duke, app / "main")
stage(src, app, pins)
print(f"Prepared Quake for {args.board} in {app}")
