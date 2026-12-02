COLORS = {
    "bg": "#F5F6FA",
    "surface": "#FFFFFF",
    "sidebar": "#FFFFFF",
    "border": "#E2E8F0",
    "primary": "#6366F1",
    "primary_hover": "#4F46E5",
    "primary_soft": "#EEF2FF",
    "text": "#1E293B",
    "text_muted": "#64748B",
    "success": "#10B981",
    "success_soft": "#ECFDF5",
    "warning": "#D97706",
    "warning_soft": "#FFFBEB",
    "danger": "#EF4444",
    "danger_hover": "#DC2626",
    "danger_soft": "#FEF2F2",
}

FONTS = {
    "logo": ("Segoe UI", 22, "bold"),
    "h1": ("Segoe UI", 22, "bold"),
    "h2": ("Segoe UI", 16, "bold"),
    "h3": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 13),
    "body_bold": ("Segoe UI", 13, "bold"),
    "small": ("Segoe UI", 12),
    "caption": ("Segoe UI", 11),
}

STATUS_LABELS = {
    "planned": "В планах",
    "reading": "Читаю",
    "completed": "Прочитано",
}

STATUS_COLORS = {
    "planned": (COLORS["warning_soft"], COLORS["warning"]),
    "reading": (COLORS["primary_soft"], COLORS["primary"]),
    "completed": (COLORS["success_soft"], COLORS["success"]),
}


def fit_and_center_dialog(dialog, owner, min_width: int, min_height: int) -> None:
    """Автоматически подгоняет размер модального окна под контент с учётом Windows DPI и центрирует его."""
    dialog.update_idletasks()
    scaling_fn = getattr(dialog, "_get_window_scaling", None)
    scaling = scaling_fn() if callable(scaling_fn) else 1.0
    if not scaling or scaling <= 0:
        scaling = 1.0

    req_w = int(dialog.winfo_reqwidth() / scaling) + 16
    req_h = int(dialog.winfo_reqheight() / scaling) + 22
    width = max(min_width, req_w)
    height = max(min_height, req_h)

    owner.update_idletasks()
    phys_w = int(width * scaling)
    phys_h = int(height * scaling)
    x = max(20, owner.winfo_rootx() + (owner.winfo_width() - phys_w) // 2)
    y = max(20, owner.winfo_rooty() + (owner.winfo_height() - phys_h) // 2)

    dialog.geometry(f"{width}x{height}+{x}+{y}")
    dialog.minsize(width, height)
    dialog.resizable(True, True)
    dialog.lift()
    dialog.focus_force()