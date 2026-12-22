"""Archive pre-fix backups (no deletion) and reorder supp_figures S02-S08 to match Result 2 order."""
from __future__ import annotations

import shutil
from pathlib import Path

BASE = Path(
    r"c:\Users\yudal\Documents\project\eGPS2\jars\egps2_collections\egps-pathway.evol.browser"
    r"\manuscripts\ydl_curated_20261215"
)
BACKUP = BASE / "previous_versions" / "pre_figorder_fix_20261217"
SUPP_DIR = BASE / "supp_figures"
FIG_DIR = BASE / "figures"

# Old -> New mapping for S02-S08:
#   Old S06-S08 (MTV-GUI JSONC)   -> New S02-S04
#   Old S02-S05 (MTV-yytree edit) -> New S05-S08
MAPPING = [
    ("S06_primates_default_display.png", "S02_primates_default_display.png"),
    ("S07_primates_jsonc_restored.png", "S03_primates_jsonc_restored.png"),
    ("S08_mtv_gui_jsonc_editor.png", "S04_mtv_gui_jsonc_editor.png"),
    ("S02_bird_multitrack_before_edit.png", "S05_bird_multitrack_before_edit.png"),
    ("S02_bird_multitrack_before_edit.svg", "S05_bird_multitrack_before_edit.svg"),
    ("S03_bird_preview_snap_arrow.png", "S06_bird_preview_snap_arrow.png"),
    ("S04_bird_editor_copy_code.png", "S07_bird_editor_copy_code.png"),
    ("S05_bird_fresh_r_replay.png", "S08_bird_fresh_r_replay.png"),
    ("S05_bird_fresh_r_replay.svg", "S08_bird_fresh_r_replay.svg"),
]


def main() -> None:
    (BACKUP / "figures").mkdir(parents=True, exist_ok=True)
    (BACKUP / "supp_figures").mkdir(parents=True, exist_ok=True)

    # 1. Back up main + supplement docx (idempotent: do not overwrite original pre-fix backup!)
    for name in (
        "MTV_manuscript_main_20261215_v7.docx",
        "MTV_manuscript_supplement_20261215_v7.docx",
    ):
        dst = BACKUP / name
        if not dst.exists():
            shutil.copy2(BASE / name, dst)
            print(f"Backed up {name} -> {dst}")

    # 2. Back up old Figure 2 assets
    for ext in ("jpg", "svg", "pdf"):
        src = FIG_DIR / f"figure_2.{ext}"
        dst = BACKUP / "figures" / f"figure_2.{ext}"
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)
            print(f"Backed up figures/figure_2.{ext}")

    # 3. Back up old S02-S08 files (from current SUPP_DIR if not already backed up)
    already_backed = (BACKUP / "supp_figures" / "S06_primates_default_display.png").exists()
    if not already_backed:
        for old_name, _ in MAPPING:
            src = SUPP_DIR / old_name
            assert src.exists(), f"Missing expected source file: {src}"
            shutil.copy2(src, BACKUP / "supp_figures" / old_name)
        print("Backed up all 9 old S02-S08 files -> previous_versions/pre_figorder_fix_20261217/supp_figures/")

        # Move old files out of SUPP_DIR into temp subfolder inside backup (never delete!),
        # then copy from backup to new names in SUPP_DIR.
        moved_dir = BACKUP / "supp_figures_replaced_originals"
        moved_dir.mkdir(parents=True, exist_ok=True)
        for old_name, _ in MAPPING:
            shutil.move(str(SUPP_DIR / old_name), str(moved_dir / old_name))
        for old_name, new_name in MAPPING:
            shutil.copy2(BACKUP / "supp_figures" / old_name, SUPP_DIR / new_name)
        print("Reordered S02-S08 cleanly in supp_figures/:")
        for old_name, new_name in MAPPING:
            print(f"  {old_name} -> {new_name}")
    else:
        print("Backup already exists; skipping S02-S08 reorder to stay idempotent.")


if __name__ == "__main__":
    main()
