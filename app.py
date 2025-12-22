from PyQt6 import QtWidgets
from PyQt6.QtCore import QMimeData, Qt
from PyQt6.QtGui import QDrag, QColor
import sys
from categorizing.categorizer import Categorizer
from importing.inout import read_all_expenses
from categorizer_window import Ui_Categorizer
from new_category import Ui_NewCategory


def text_dialog(window_title, initial_text=""):
    dialog = QtWidgets.QDialog()
    ui = Ui_NewCategory()
    ui.setupUi(dialog)
    dialog.setObjectName(window_title)
    ui.line_category.setText(initial_text)
    ui.line_category.setFocus()
    ret = dialog.exec()
    if not ret:
        return None
    text = ui.line_category.text()
    return text

class CategoryList(QtWidgets.QWidget):
    def __init__(self, name, select_handler, changed_handler=None):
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
        if changed_handler:
            self.list.itemChanged.connect(changed_handler)

    def addItem(self, item):
        self.list.addItem(item)

    def addItems(self, items):
        self.list.addItems(items)

    def selectedIndices(self):
        return [idx.row() for idx in self.list.selectedIndexes()]
    
    def setItemText(self, index, text):
        self.list.item(index).setText(text)

    def itemText(self, index):
        return self.list.item(index).text()

class CategoryListItem(QtWidgets.QListWidgetItem):
    def __init__(self, text):
        super().__init__()
        self.setText(text)

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, categorizer):
        super().__init__()
        self.categorizer = categorizer
        self.lists = {}

        self.ui = Ui_Categorizer()
        self.ui.setupUi(self)

        self.ui.button_addCategory.clicked.connect(self.new_cat_dialog)
        self.ui.button_edit.clicked.connect(self.edit_keyword)
        self.ui.button_save.clicked.connect(self.save)
        self.ui.button_load.clicked.connect(self.load)

        self.add_category("Unsorted")

        self.ui.list_remaining.itemClicked.connect(self.search_statements)
        
        self.ui.list_remaining.doubleClicked.connect(self._add_keyword_selected)
        # self.search_bar.textChanged.connect(self.search_statements)
        self.ui.line_search.returnPressed.connect(self._add_keyword_lineEdit)
        self.ui.list_matches.itemSelectionChanged.connect(self.show_statement_details)

        self.reload()

    def reload(self):
        self.ui.line_search.clear()
        self.ui.list_matches.clear()
        self.lists["Unsorted"].list.clear()
        for comp in self.categorizer.known_companies:
            self.lists["Unsorted"].addItem(comp.name)
        self.ui.list_remaining.clear()
        self.ui.list_remaining.addItems(self.categorizer.get_unsorted())

    def new_cat_dialog(self, event):
        text = text_dialog("New Category")
        if text:
            self.add_category(cat)
    
    def edit_keyword(self, event):
        for i in self.lists["Unsorted"].selectedIndices():
            keyword = self.lists["Unsorted"].itemText(i)
            changed = text_dialog("Edit Keyword", keyword)
            if changed and keyword != changed:    
                self.categorizer.change_name(keyword, changed)
                # self.lists["Unsorted"].setItemText(i, changed)
        self.categorizer.refresh()
        self.reload()
    
    def selection_changed(self, event):
        self.ui.list_matches.clear()
        matches = self.categorizer.search_known(event.text())
        self.ui.list_matches.addItems(matches)

    def get_statements(self, event):
        self.ui.list_matches.clear()
        matches = self.categorizer.search_unknown(event.text())
        self.ui.list_matches.addItems(matches)

    def search_statements(self, event):
        unsorted_items, sorted_items = self.categorizer.get_matches(event.text())
        self.ui.list_matches.clear()
        self.ui.list_matches.addItems(unsorted_items)
        for item in sorted_items:
            list_item = QtWidgets.QListWidgetItem()
            list_item.setText(item)
            list_item.setForeground(QColor("#BBBBBB"))
            self.ui.list_matches.addItem(list_item)

    def _add_keyword_selected(self, event):
        item = self.ui.list_remaining.itemFromIndex(event)
        print(f"adding {item.text()}")
        self.categorizer.add_entity(item.text())
        self.categorizer.refresh()
        self.reload()

    def _add_keyword_lineEdit(self):
        print(f"adding {self.sender().text()}")
        self.categorizer.add_entity(self.sender().text())
        self.categorizer.refresh()
        self.reload()

    def add_keyword(self, category, keyword):
        self.lists[category].addItem(keyword)
        self.categorizer.add_keyword(category, keyword)
        self.refresh_remaining()

    def add_category(self, name):
        _list = CategoryList(name, self.selection_changed)
        self.lists[name] = _list
        self.ui.layout_categories.addWidget(_list)

    def refresh_remaining(self):
        self.ui.list_remaining.clear()
        self.ui.list_remaining.addItems(self.categorizer.unsorted_items)

    def show_statement_details(self):
        statement = self.sender().currentItem().text()
        sm = self.categorizer.get_statement(statement)
        if sm is not None:
            self.ui.label_receiver.setText( sm.get_receiver() )
            self.ui.label_statement.setText( sm.get_statement() )
            self.ui.label_amount.setText( sm.get_amount() )
            self.ui.label_date.setText( sm.get_date() )
            self.ui.label_company.setText( sm.get_company() )

    def save(self):
        pass

    def load(self):
        pass


if __name__=="__main__":
    folder = "/home/thomas/Documents/Docs/INGDiBa/Personal/Ausgaben/"
    df = read_all_expenses(folder, date_column="Buchung", 
                                        delimiter=";", encoding="cp1252")
    cat = Categorizer(df, rec_col="Auftraggeber/Empfänger")
    cat.sort()
    cat.merge_companies(lev_perc=0.2)

    app = QtWidgets.QApplication(sys.argv)

    window = MainWindow(cat)
    window.show()  # Windows are hidden by default.

    # Start the event loop.
    app.exec()
