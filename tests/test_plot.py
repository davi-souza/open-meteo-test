import unittest
from unittest.mock import patch

import pandas as pd

from weather.plot import save_plot


class PlotTests(unittest.TestCase):
    def test_charts_show_each_city_and_measurement_in_order(self):
        frame = pd.DataFrame(
            {
                "City": ["B", "A", "A"],
                "Temperature (C)": [20, 10, 5],
                "Humidity (%)": [80, 60, 40],
                "Wind Speed (m/s)": [5, 3, 2],
            }
        )
        figures = []

        def capture(figure, output):
            figures.append(figure)

        with patch("matplotlib.figure.Figure.savefig", capture):
            save_plot(frame, "weather.png")

        for axis, column in zip(
            figures[0].axes,
            ("Temperature (C)", "Humidity (%)", "Wind Speed (m/s)"),
        ):
            self.assertEqual(axis.get_ylabel(), column)
            self.assertEqual(
                [label.get_text() for label in axis.get_xticklabels()], ["B", "A", "A"]
            )
            self.assertEqual(
                [bar.get_height() for bar in axis.patches], frame[column].tolist()
            )
