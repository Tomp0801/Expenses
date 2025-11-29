from PyQt6 import QtWidgets
from PyQt6.QtCore import QMimeData, Qt
from PyQt6.QtGui import QDrag
import sys
from categorizing.categorizer import Categorizer
from importing.inout import read_all_expenses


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

    def addItems(self, items):
        self.list.addItems(items)

class CategoryListItem(QtWidgets.QListWidgetItem):
    def __init__(self, text):
        super().__init__()
        self.setText(text)

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, categorizer):
        super().__init__()
        self.categorizer = categorizer

        main_layout = QtWidgets.QVBoxLayout()
        self.list_layout = QtWidgets.QHBoxLayout()

        self.lists = {}
        self.add_category("Found")

        list_widget = QtWidgets.QWidget()
        list_widget.setLayout(self.list_layout)

        main_layout.addWidget(list_widget)

        self.matches_list = QtWidgets.QListWidget()
        main_layout.addWidget(self.matches_list)

        self.remaining_list = QtWidgets.QListWidget()
        self.remaining_list.itemClicked.connect(self.get_statements)
        main_layout.addWidget(self.remaining_list)

        self.search_bar = QtWidgets.QLineEdit()
        # self.search_bar.textChanged.connect(self.search)
        self.search_bar.returnPressed.connect(self.enter)
        main_layout.addWidget(self.search_bar)

        widget_main = QtWidgets.QWidget()
        widget_main.setLayout(main_layout)
        self.setCentralWidget(widget_main)
        self.reload()

    def reload(self):
        self.search_bar.clear()
        self.matches_list.clear()
        self.lists["Found"].list.clear()
        for comp in self.categorizer.known_companies:
            self.lists["Found"].addItem(comp.name)
        self.remaining_list.clear()
        self.remaining_list.addItems(self.categorizer.get_unsorted())
    
    def selection_changed(self, event):
        self.matches_list.clear()
        matches = self.categorizer.search_known(event.text())
        self.matches_list.addItems(matches)

    def get_statements(self, event):
        self.matches_list.clear()
        matches = self.categorizer.search_unknown(event.text())
        self.matches_list.addItems(matches)

    def search(self):
        matches, _ = self.categorizer.search_known(self.sender().text())
        self.matches_list.clear()
        self.matches_list.addItems(matches)

    def enter(self):
        print(f"adding {self.sender().text()}")
        self.categorizer.add_company(self.sender().text())
        self.categorizer.refresh()
        self.reload()

    def add_keyword(self, category, keyword):
        self.lists[category].addItem(keyword)
        self.categorizer.add_keyword(category, keyword)
        self.refresh_remaining()

    def add_category(self, name):
        _list = CategoryList(name, self.selection_changed)
        self.lists[name] = _list
        self.list_layout.addWidget(_list)

    def refresh_remaining(self):
        self.remaining_list.clear()
        self.remaining_list.addItems(self.categorizer.unsorted_items)


if __name__=="__main__":
    folder = "/home/thomas/Documents/Docs/INGDiBa/Partner/Ausgaben/"
    df = read_all_expenses(folder, date_column="Buchung", 
                                        delimiter=";", encoding="cp1252")
    cat = Categorizer(df)
    cat.sort()
    cat.merge_companies(lev_perc=0.2)

    app = QtWidgets.QApplication(sys.argv)

    window = MainWindow(cat)
    window.show()  # Windows are hidden by default.

    # Start the event loop.
    app.exec()
