"""Design tokens for native Qt chrome (SDA light default, Fusion dark optional)."""

from __future__ import annotations

# Classic SDA desktop — light gray/white workspace (default).
SDA_LIGHT = {
    "bg_app": "#f4f6f9",
    "bg_surface": "#ffffff",
    "bg_panel": "#f0f2f5",
    "bg_elevated": "#ffffff",
    "bg_input": "#ffffff",
    "border": "#d8dde6",
    "border_focus": "#2196f3",
    "text": "#333333",
    "text_muted": "#6b7280",
    "accent": "#2196f3",
    "accent_hover": "#1976d2",
    "accent_pressed": "#1565c0",
    "danger": "#d32f2f",
    "danger_hover": "#c62828",
    "success": "#2e7d32",
    "warning": "#ed6c02",
    "radius_sm": "4px",
    "radius_md": "6px",
    "padding_md": "2px",
}

# Autodesk Fusion–like dark workspace (optional).
FUSION_DARK = {
    # Tuned toward Fusion desktop home / workspace blues
    "bg_app": "#2b323b",
    "bg_surface": "#323a44",
    "bg_panel": "#252c34",
    "bg_elevated": "#3a4450",
    "bg_input": "#2f383f",
    "border": "#434c58",
    "border_focus": "#0696d7",
    "text": "#e8edf3",
    "text_muted": "#9aa3ad",
    "accent": "#0696d7",
    "accent_hover": "#0577ad",
    "accent_pressed": "#04608f",
    "danger": "#e34850",
    "danger_hover": "#c9343c",
    "success": "#5bb98b",
    "warning": "#f5a623",
    "radius_sm": "4px",
    "radius_md": "6px",
    "padding_md": "2px",
}