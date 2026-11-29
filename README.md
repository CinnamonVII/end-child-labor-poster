# END CHILD LABOR. (1912) — Blender 5.3 Cycles Poster

Repository containing all scripts, `base_child_local.blend`, `top_hat.glb`, and the Colab asset fetcher for the **END CHILD LABOR.** movie poster (`Epic v3.6`).

## Update an already-running Colab L4 session (without restarting runtime)

Run in any cell of your existing Colab tab:

```python
REPO = "/content/end-child-labor-poster"
!if [ -d "$REPO/.git" ]; then git -C "$REPO" pull --ff-only; else git clone --depth=1 https://github.com/CinnamonVII/end-child-labor-poster.git "$REPO"; fi
!mkdir -p /content/epic_v3 /content/poster_assets_2/polyhaven/top_hat
!cp -f "$REPO"/epic_v3/*.py /content/epic_v3/
!cp -n "$REPO"/epic_v3/base_child_local.blend /content/epic_v3/base_child_local.blend
!cp -n "$REPO"/poster_assets_2/polyhaven/top_hat/top_hat.glb /content/poster_assets_2/polyhaven/top_hat/top_hat.glb
```

Then re-run your preview/render cell.
