#!/usr/bin/env python3
"""
colab_pull_and_render.py — Idempotent one-shot Colab runner:
  1. Installs Blender 5.3.0 + system libs + pdftoppm if missing (skips if cached).
  2. Syncs epic_v3/*.py, base_child_local.blend, and top_hat.glb from repo.
  3. Runs fetch_colab_assets_v3.py if any required asset is missing (skips if cached).
  4. Renders --preview (default), --clay, or --final via Cycles --fast-vdb,
     displays inline in Colab, and triggers browser download.
"""
import argparse
import os
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent
WORK = Path("/content/epic_v3")
OUT_DIR = WORK / "out"
ASSETS = Path("/content/poster_assets_2")
BLENDER_BIN = Path("/content/blender-5.3.0-linux-x64/blender")


def ensure_blender_and_deps():
    if shutil.which("pdftoppm") is None:
        print("Installing poppler-utils + GL/X runtime libraries...")
        subprocess.run(
            "apt-get -qq update && apt-get -qq install -y "
            "poppler-utils libxrender1 libxi6 libxxf86vm1 libxfixes3 libgl1 libxkbcommon0 libsm6",
            shell=True,
            check=True,
        )
    if not BLENDER_BIN.exists():
        print("Downloading Blender 5.3.0 for Linux x64...")
        subprocess.run([
            "wget", "-q", "--show-progress",
            "https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz",
            "-O", "/content/blender53.tar.xz",
        ], check=True)
        subprocess.run(["tar", "-xf", "/content/blender53.tar.xz", "-C", "/content/"], check=True)
        Path("/content/blender53.tar.xz").unlink(missing_ok=True)
    subprocess.run([str(BLENDER_BIN), "--version"], check=True)


def sync_repo_files():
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


def ensure_assets():
    required = [
        WORK / "base_child_local.blend",
        ASSETS / "polyhaven/top_hat/top_hat.glb",
        ASSETS / "ambientcg/Rock035_8K-PNG/Rock035_8K-PNG_Color.png",
        ASSETS / "hdri/kloppenheim_06_24k.exr",
        ASSETS / "vdb/wdas_cloud/wdas_cloud/wdas_cloud_quarter.vdb",
        ASSETS / "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0080.vdb",
        ASSETS / "vdb/packs/GroundExplosionVDB/ground_explosion/ground_explosion_VDB/ground_explosion_0035.vdb",
        ASSETS / "documents/mcguffey/page-03.png",
        ASSETS / "fonts/Cinzel-Bold.ttf",
        ASSETS / "fonts/CormorantGaramond-Medium.ttf",
    ]
    missing = [p for p in required if not p.exists()]
    if missing:
        print(f"Fetching missing assets ({len(missing)} check points)...")
        env = {**os.environ, "POSTER_ASSET_ROOT": str(ASSETS)}
        subprocess.run(["python3", str(WORK / "fetch_colab_assets_v3.py")], env=env, check=True)
    still_missing = [str(p) for p in required if not p.exists()]
    assert not still_missing, f"Missing assets after fetch: {still_missing}"
    print(f"All {len(required)} critical assets verified in {ASSETS}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true", help="Render 1800x2700 @ 96 samples")
    ap.add_argument("--clay", action="store_true", help="Render 600x900 @ 24 samples clay pass")
    args = ap.parse_args()

    ensure_blender_and_deps()
    sync_repo_files()
    ensure_assets()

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
    subprocess.run(
        [str(BLENDER_BIN), "--background", "--python", str(WORK / "epic_master.py"), "--", *cmd_args],
        env=env,
        check=True,
    )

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
