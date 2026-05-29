from pathlib import Path

from PIL import Image

# Windows uses small icon sizes in the taskbar, so the ICO should embed them directly.
ICON_SIZES = [(16, 16), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]


def build_icon(source_path: str = "icon.png", output_path: str = "icon.ico") -> Path:
    source = Path(source_path)
    target = Path(output_path)
    with Image.open(source) as image:
        image.convert("RGBA").save(target, format="ICO", sizes=ICON_SIZES)
    return target


if __name__ == "__main__":
    created_icon = build_icon()
    print(f"Created transparent multi-size Windows icon: {created_icon.name}")
