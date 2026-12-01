import numpy as np
from PyQt6 import QtWidgets, QtCore
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPixmap, QBrush
from PyQt6.QtWidgets import QSizePolicy
import sys
import os
import subprocess
import platform
from ui_overview import Ui_MainWindow
import matplotlib.pyplot as plt
from argparse import ArgumentParser
import configparser
from categorizing.categorizer import Categorizer
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from categorizing.utils import moving_average

class GraphView(QtWidgets.QGroupBox):
    def __init__(self, parent):
        super().__init__(parent)

        # Canvas
        self.fig = Figure(figsize=(6, 4))
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMinimumSize(300, 100)
        self.canvas.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        # Combobox and Groupbox layout
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        self.comboBox = QtWidgets.QComboBox(parent=self)
        self.layout = QtWidgets.QVBoxLayout(self)
        self.layout.addWidget(self.comboBox)
        self.layout.addWidget(self.canvas)
        self.data = None
        self.dates = None
        self.smoothing = 1

    def set_options(self, options: list[str]):
        self.comboBox.clear()
        self.comboBox.addItems(options)

    def set_data(self, dates: list, data: dict):
        self.dates = dates
        self.data = data
        self.comboBox.currentTextChanged.connect(self.update)
        self.set_options(list(data.keys()))

    def update(self, val=None, smoothing=None):
        if smoothing is not None:
            self.smoothing = smoothing
        w = self.smoothing
        text = self.comboBox.currentText()
        print(f"update {text} with {w}")
        if self.data is not None and text in self.data:
            data = self.data[text]
            if w > 1:
                data = moving_average(data, w, crop=True)
                end = -(w-w//2-1)
                start = w // 2
                if end == 0:
                    end = -1
                    start -= 1
                dates = self.dates[start:end]
            else:
                dates = self.dates
            self.ax.clear()
            self.ax.plot(dates, data)
            self.ax.set_ylim(bottom=0)
            self.canvas.draw()  # triggers repaint

        

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, dir=None):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.dir = dir
        self.graphs: list[GraphView] = []
        if self.dir is not None:
            self.load_dir(self.dir)
        self.add_graph()
        
        self.ui.slider_smoothing.valueChanged.connect(self.set_smoothing)
        self.ui.pushButton_addGraph.clicked.connect(self.add_graph)

    def add_graph(self):
        g = GraphView(self)
        self.graphs.append(g)
        self.ui.layout_graphs.addWidget(g)
        g.set_data(self.dates, self.data)

    def load_dir(self, folder):
        config = configparser.ConfigParser()
        config.read(os.path.join(folder, "config.ini"), encoding="utf-8")
        config.read(os.path.join(folder, "config.ini"), encoding=config["categorizing"]["encoding"])
        self.cat = Categorizer(folder, config["categorizing"], depth=1)

        self.expenses, indices_not_found = self.cat.collect()
        print(f"{len(indices_not_found)} entries not categorized")
        self.dates, dfs = self.cat.divide_by_days()
        self.data = {}
        for i, df in enumerate(dfs):
            expenses, _ = self.cat.collect(df, expenses={})
            for category in expenses:
                if not category in self.data:
                    self.data[category] = [0] * len(dfs)
                self.data[category][i] = (expenses[category]["total"])
        
        self.ui.label_folder.setText(folder)

        for graph in self.graphs:
            graph.set_data(self.dates, self.data)

    def set_smoothing(self):
        v = int(self.ui.slider_smoothing.value())
        for g in self.graphs:
            g.update(smoothing=v)



def parse_args(args):
    parser = ArgumentParser("Expenses",
                            description="")
    parser.add_argument("-d", "--dir", type=str, default=None,
                        help="Folder containing csv data and config.ini")
    return parser.parse_args(args)

if __name__=="__main__":
    app = QtWidgets.QApplication(sys.argv)

    args = parse_args(sys.argv[1:])

    window = MainWindow(args.dir)
    window.show()  # Windows are hidden by default.

    # Start the event loop.
    app.exec()
