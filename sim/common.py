"""Shared plotting style for the validation figures."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 150, "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25,
})
TEAL, CYAN, VIOLET, AMBER, RED, GREY = "#0f9d8a", "#0284c7", "#7c3aed", "#d97706", "#dc2626", "#6b7280"
