"""Save weather comparisons as a PNG without requiring a graphical display."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


def save_plot(frame, output):
    figure = Figure(figsize=(max(8, len(frame) * 0.7), 10), layout="constrained")
    FigureCanvasAgg(figure)
    for axis, column in zip(
        figure.subplots(3, 1),
        ("Temperature (C)", "Humidity (%)", "Wind Speed (m/s)"),
    ):
        positions = range(len(frame))
        axis.bar(positions, frame[column])
        axis.set_xticks(positions, frame["City"], rotation=45, ha="right")
        axis.set_ylabel(column)
        if frame.empty:
            axis.text(0.5, 0.5, "No data", ha="center", transform=axis.transAxes)
    figure.savefig(output)
