#!/usr/bin/env python3
"""Colab helper: sync repo files into /content/epic_v3 (preserving /content/poster_assets_2) and render."""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

REPO = Path("/content/end-child-labor-poster")
WORK = Path("/content/epic_v3")
OUT_DIR = WORK / "out"
ASSETS = Path("/content/poster_assets_2")
BLENDER_BIN = Path("/content/blender-5.3.0-linux-x64/blender")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true", help="Render 1800x2700 @ 96 samples instead of 600x900 preview")
    ap.add_argument("--clay", action="store_true", help="Render 600x900 @ 24 samples clay pass")
    args = ap.parse_args()

    WORK.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    top_hat_dir = ASSETS / "polyhaven" / "top_hat"
    top_hat_dir.mkdir(parents=True, exist_ok=True)

    for src in (REPO / "epic_v3").glob("*.py"):
        shutil.copy2(src, WORK / src.name)

    bc_dst = WORK / "base_child_local.blend"
    if not bc_dst.exists():
        shutil.copy2(REPO / "epic_v3" / "base_child_local.blend", bc_dst)

    th_dst = top_hat_dir / "top_hat.glb"
    if not th_dst.exists():
        shutil.copy2(REPO / "poster_assets_2" / "polyhaven" / "top_hat" / "top_hat.glb", th_dst)

    rev = subprocess.check_output(["git", "-C", str(REPO), "log", "-1", "--oneline"], text=True).strip()
    print(f"Synced repo ({rev}) -> {WORK}")

    if args.final:
        cmd_args = ["--final", "--fast-vdb", "--w=1800", "--h=2700", "--samples=96", f"--outdir={OUT_DIR}"]
        show_files = [OUT_DIR / "END_CHILD_LABOR_FINAL.jpg", OUT_DIR / "END_CHILD_LABOR_FINAL.png"]
    elif args.clay:
        cmd_args = ["--clay", "--fast-vdb", "--w=600", "--h=900", "--samples=24", f"--outdir={OUT_DIR}", "--out=preview_clay.png"]
        show_files = [OUT_DIR / "preview_clay.png"]
    else:
        cmd_args = ["--preview", "--fast-vdb", "--w=600", "--h=900", "--samples=32", f"--outdir={OUT_DIR}", "--out=preview_lookdev.png"]
        show_files = [OUT_DIR / "preview_lookdev.png"]

    for p in show_files:
        p.unlink(missing_ok=True)

    env = {**os.environ, "POSTER_ASSET_ROOT": str(ASSETS), "POSTER_WORK_ROOT": str(OUT_DIR)}
    subprocess.run([str(BLENDER_BIN), "--background", "--python", str(WORK / "epic_master.py"), "--", *cmd_args], env=env, check=True)

    for p in show_files:
        assert p.exists(), f"Missing expected render output: {p}"

    try:
        from IPython.display import Image, display
        from google.colab import files
        display(Image(str(show_files[0]), width=500))
        for p in show_files:
            files.download(str(p))
    except ImportError:
        print("Render finished:", [str(p) for p in show_files])


if __name__ == "__main__":
    main()
