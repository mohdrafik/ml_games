import io
from functools import lru_cache

import numpy as np
import streamlit as st
from matplotlib.figure import Figure
from sklearn.linear_model import LinearRegression


def _training_data():
    """The blue 'historical student' dots: same data every time (fixed seed 42)."""
    rng = np.random.RandomState(42)
    x = np.linspace(0, 10, 50)
    y = 4.5 * x + 12 + (rng.randn(50) * 5)
    return x, y


@lru_cache(maxsize=1)
def _fitted_line():
    """Slope and intercept of the red regression line, fitted once to the blue dots."""
    x, y = _training_data()
    model = LinearRegression().fit(x.reshape(-1, 1), y)
    return float(model.coef_[0]), float(model.intercept_)


def get_linear_regression_prediction(target_hour):
    """The AI's prediction for the game: the marks the drawn red line shows at `target_hour`.

    Uses exactly the same fitted line as the plot (about 4.21 x hours + 12.32), so a
    student who reads the red line correctly gets the full 100 points. Rounded to
    1 decimal, like the study hours, so an exact answer can be typed in.
    """
    slope, intercept = _fitted_line()
    return round(slope * float(target_hour) + intercept, 1)


def get_polynomial_regression_prediction(target_hour):
    """Placeholder for future implementation."""
    return (target_hour ** 2 * 0.5) + 10

def draw_ml_plot():
    """Generates the matplotlib figure for the game and visualizer.

    Built with matplotlib's Figure class instead of pyplot, so the figure is not kept in
    pyplot's global list and is freed from memory as soon as it is no longer used.
    """
    x, y = _training_data()
    slope, intercept = _fitted_line()
    y_pred = slope * x + intercept           # the red line (same line the game scores against)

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