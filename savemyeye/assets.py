from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from PIL import Image

from .paths import AppPaths

ImageSize = tuple[int, int]


class ImageStore:
    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths
        self._cache: dict[tuple[object, ...], ctk.CTkImage] = {}

    def themed(self, light_path: str, dark_path: str, size: ImageSize) -> ctk.CTkImage:
        key = ("themed", light_path, dark_path, size)
        if key not in self._cache:
            light_image = self._open_resized(self.paths.runtime_image_path(light_path), size)
            dark_image = self._open_resized(self.paths.runtime_image_path(dark_path), size)
            self._cache[key] = ctk.CTkImage(light_image=light_image, dark_image=dark_image, size=size)
        return self._cache[key]

    def single(self, image_path: str, size: ImageSize) -> ctk.CTkImage:
        key = ("single", image_path, size)
        if key not in self._cache:
            image = self._open_resized(self.paths.runtime_image_path(image_path), size)
            self._cache[key] = ctk.CTkImage(light_image=image, dark_image=image, size=size)
        return self._cache[key]

    @staticmethod
    def _open_resized(path: Path, size: ImageSize) -> Image.Image:
        with Image.open(path) as image:
            return image.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
