import io

import numpy as np
import streamlit as st
from matplotlib.figure import Figure
from sklearn.linear_model import LinearRegression

def get_linear_regression_prediction(target_hour):
    """Calculates the AI's prediction for the game based on the target hour."""
    return (target_hour * 4.5) + 12


def get_polynomial_regression_prediction(target_hour):
    """Placeholder for future implementation."""
    return (target_hour ** 2 * 0.5) + 10

def draw_ml_plot():
    """Generates the matplotlib figure for the game and visualizer.

    Built with matplotlib's Figure class instead of pyplot, so the figure is not kept in
    pyplot's global list and is freed from memory as soon as it is no longer used.
    """
    rng = np.random.RandomState(42)          # same data every time (was np.random.seed(42))
    x = np.linspace(0, 10, 50)
    y = 4.5 * x + 12 + (rng.randn(50) * 5)

    model = LinearRegression().fit(x.reshape(-1, 1), y)
    y_pred = model.predict(x.reshape(-1, 1))

    fig = Figure(figsize=(8, 4))
    ax = fig.subplots()
    ax.scatter(x, y, color='blue', alpha=0.5, label='Historical Student Data')
    ax.plot(x, y_pred, color='red', linewidth=2, label='Regression Line')
    ax.set_xlabel("Study Hours")
    ax.set_ylabel("Marks")
    ax.legend()

    return fig


@st.cache_data
def ml_plot_png():
    """The game plot as PNG bytes, drawn once and then reused by every player and every rerun.

    The plot never changes (fixed seed), so redrawing it on each refresh only cost CPU and memory.
    """
    buf = io.BytesIO()
    draw_ml_plot().savefig(buf, format="png", bbox_inches="tight")
    return buf.getvalue()