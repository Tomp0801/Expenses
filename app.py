from PyQt6 import QtWidgets
from PyQt6.QtCore import QMimeData, Qt
from PyQt6.QtGui import QDrag
import sys
from categorizing.categorizer import Categorizer

class CategoryList(QtWidgets.QWidget):
    def __init__(self, name, select_handler):
        super().__init__()
        self.name = name
        self.label = QtWidgets.QLabel()
        self.label.setText(name)
        self.list = QtWidgets.QListWidget()
        self.list.setAcceptDrops(True)
        self.list.setDragDropMode(QtWidgets.QAbstractItemView.DragDropMode.DragDrop)
        self.list.setDragDropOverwriteMode(False)
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.main_layout = QtWidgets.QVBoxLayout()
        self.main_layout.addWidget(self.label)
        self.main_layout.addWidget(self.list)
        self.setLayout(self.main_layout)
        self.list.itemClicked.connect(select_handler)

    def addItem(self, item):
        self.list.addItem(item)

class CategoryListItem(QtWidgets.QListWidgetItem):
    def __init__(self, text):
        super().__init__()
        self.setText(text)

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, categorizer):
        super().__init__()
        self.categorizer = categorizer

        main_layout = QtWidgets.QVBoxLayout()
        list_layout = QtWidgets.QHBoxLayout()

        self.lists = []
        for cat, items in self.categorizer._categories.items():
            clist = CategoryList(cat, self.selection_changed)
            for item in items:
                list_item = QtWidgets.QListWidgetItem()
                list_item.setText(item)
                clist.addItem(list_item)
            list_layout.addWidget(clist)
        
        list_widget = QtWidgets.QWidget()
        list_widget.setLayout(list_layout)

        main_layout.addWidget(list_widget)

        self.matches_list = QtWidgets.QListWidget()

        main_layout.addWidget(self.matches_list)

        self.search_bar = QtWidgets.QLineEdit()
        self.search_bar.textChanged.connect(self.search)
        main_layout.addWidget(self.search_bar)

        widget_main = QtWidgets.QWidget()
        widget_main.setLayout(main_layout)
        self.setCentralWidget(widget_main)
    
    def selection_changed(self, event):
        self.matches_list.clear()
        matches = self.categorizer.get_matches(event.text())
        self.matches_list.addItems(matches)

    def search(self):
        matches = self.categorizer.get_matches(self.sender().text())
        self.matches_list.clear()
        self.matches_list.addItems(matches)


if __name__=="__main__":
    cat = Categorizer.from_config("/home/thomas/Documents/Docs/INGDiBa/Partner/Ausgaben/")

    app = QtWidgets.QApplication(sys.argv)

    window = MainWindow(cat)
    window.show()  # Windows are hidden by default.

    # Start the event loop.
    app.exec()
