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