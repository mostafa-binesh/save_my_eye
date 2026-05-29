from PIL import Image

# Windows uses small icon sizes in the taskbar, so the ICO should embed them directly.
ICON_SIZES = [(16, 16), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)]

img = Image.open("icon.png").convert("RGBA")
img.save("icon.ico", format="ICO", sizes=ICON_SIZES)

print("Created transparent multi-size Windows icon: icon.ico")
