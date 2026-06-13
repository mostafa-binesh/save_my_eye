"""Shared widget-creation utilities used across the SaveMyEye UI.

These helpers eliminate repeated boilerplate for common layout patterns
(cards, section headers, two-column grids) so that each tab builder
stays focused on its unique content.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

import customtkinter as ctk

from .theme import (
    ACCENT,
    ACCENT_HOVER,
    BORDER,
    BUTTON_TEXT,
    CARD_BG,
    CARD_SOFT,
    MUTED,
    TEXT,
)

if TYPE_CHECKING:
    from .app import SaveMyEyeApp


def create_card_frame(
    parent,
    *,
    corner_radius: int = 22,
    fg_color=CARD_BG,
    border_width: int = 1,
    border_color=BORDER,
    **kwargs,
) -> ctk.CTkFrame:
    """Create a standard card frame with consistent styling."""
    return ctk.CTkFrame(
        parent,
        fg_color=fg_color,
        corner_radius=corner_radius,
        border_width=border_width,
        border_color=border_color,
        **kwargs,
    )


def create_section_header(
    parent,
    app: "SaveMyEyeApp",
    title: str,
    hint: str,
    *,
    title_size: int = 22,
    hint_size: int = 12,
    padx: int = 22,
    title_pady: tuple[int, int] = (22, 4),
    hint_pady: tuple[int, int] = (0, 18),
    hint_wraplength: int | None = None,
) -> None:
    """Render a section title + hint label pair inside *parent*."""
    justify, anchor = app.align()
    ctk.CTkLabel(
        parent,
        text=app.rtl(title),
        font=app.ui_font(title_size, "bold", "display"),
        text_color=TEXT,
        anchor=anchor,
        justify=justify,
    ).pack(fill="x", padx=padx, pady=title_pady)

    hint_kwargs: dict = {}
    if hint_wraplength is not None:
        hint_kwargs["wraplength"] = hint_wraplength

    ctk.CTkLabel(
        parent,
        text=app.rtl(hint),
        font=app.ui_font(hint_size),
        text_color=MUTED,
        anchor=anchor,
        justify=justify,
        **hint_kwargs,
    ).pack(fill="x", padx=padx, pady=hint_pady)


def setup_two_column_grid(tab, uniform_name: str = "col") -> None:
    """Configure a tab frame with a standard two-column layout."""
    tab.grid_columnconfigure(0, weight=1, uniform=uniform_name)
    tab.grid_columnconfigure(1, weight=1, uniform=uniform_name)
    tab.grid_rowconfigure(0, weight=1)


def create_option_menu(
    parent,
    app: "SaveMyEyeApp",
    values: list[str],
    current_value: str,
    command: Callable,
    *,
    anchor: str | None = None,
) -> ctk.CTkOptionMenu:
    """Create a styled CTkOptionMenu with consistent accent colors."""
    if anchor is None:
        _, anchor = app.align()
    menu = ctk.CTkOptionMenu(
        parent,
        values=values,
        command=command,
        corner_radius=16,
        fg_color=ACCENT,
        button_color=ACCENT,
        button_hover_color=ACCENT_HOVER,
        dropdown_fg_color=CARD_BG,
        dropdown_hover_color=CARD_SOFT,
        font=app.ui_font(13),
        dropdown_font=app.ui_font(13),
        anchor=anchor,
        text_color=BUTTON_TEXT,
    )
    menu.set(current_value)
    return menu
