"""Optional charts for exploratory analysis in a Python shell."""
import matplotlib.pyplot as plt
from .analysis import normalize_prices


def plot_multiple(prices):
    ax = normalize_prices(prices).plot(title="Growth of 100", ylabel="Indexed value")
    ax.grid(alpha=0.2)
    plt.tight_layout()
    plt.show()
