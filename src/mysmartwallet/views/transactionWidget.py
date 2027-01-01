import logging

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QLabel,
    QPushButton,
    QStyledItemDelegate,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from mysmartwallet.models.category import Category
from mysmartwallet.models.transaction import Transaction

logger = logging.getLogger(__name__)


class CategoryDelegate(QStyledItemDelegate):
    """Let the user choose a category from a list in a table cell"""

    categoryChosen = Signal(str, str)  # label, category name

    def __init__(self, labelColumn: int, parent: QWidget):
        """Initialize the delegate

        Parameters
        ----------
        labelColumn : int
            Column holding the label of the transactions
        parent : QWidget
            Parent widget
        """
        super().__init__(parent)
        self.labelColumn = labelColumn
        self.categories: list[Category] = []

    def createEditor(self, parent, option, index):
        """Create the list of categories, with sub-categories indented"""
        editor = QComboBox(parent)
        for category in self._sortedByParent():
            indent = "" if category.isRoot else "    "
            editor.addItem(indent + category.name, category.name)
        editor.activated.connect(lambda: self._onActivated(editor))
        return editor

    def setEditorData(self, editor, index):
        """Select the current category, or nothing if it is not in the list"""
        editor.setCurrentIndex(editor.findData(index.data()))

    def setModelData(self, editor, model, index):
        """Announce the choice. The table is updated once the choice is saved"""
        name = editor.currentData()
        if name and name != index.data():
            label = index.siblingAtColumn(self.labelColumn).data()
            self.categoryChosen.emit(label, name)

    def _onActivated(self, editor: QComboBox):
        """Validate as soon as a category is clicked"""
        self.commitData.emit(editor)
        self.closeEditor.emit(editor)

    def _sortedByParent(self) -> list[Category]:
        """Sort the categories so that each one follows its parent"""
        ids = {category.id for category in self.categories}
        children: dict[int | None, list[Category]] = {}
        for category in self.categories:
            parentId = category.parentId if category.parentId in ids else None
            children.setdefault(parentId, []).append(category)

        def descendants(parentId: int | None) -> list[Category]:
            result = []
            for category in children.get(parentId, []):
                result += [category, *descendants(category.id)]
            return result

        return descendants(None)


class TransactionWidget(QWidget):
    """Transaction widget to display a table of transactions"""

    importClicked = Signal(str)
    categoryChosen = Signal(str, str)  # label, category name

    LABEL_COLUMN = 2
    CATEGORY_COLUMN = 4

    def __init__(self):
        """Initialize the widget"""
        super().__init__()
        self.setWindowTitle("Transaction Widget")
        self.setMinimumSize(600, 300)

        self._setupUi()
        self._connectSignals()

    def _setupUi(self):
        """Create the ui of the widget"""
        layout = QVBoxLayout(self)

        self.title = QLabel("Transactions")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.importButton = QPushButton("Import Transactions")

        self.table = QTableView()

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(
            ["Date", "Account", "Label", "Amount", "Category"]
        )
        self.table.setModel(self.model)

        self.categoryDelegate = CategoryDelegate(self.LABEL_COLUMN, self.table)
        self.table.setItemDelegateForColumn(self.CATEGORY_COLUMN, self.categoryDelegate)

        layout.addWidget(self.title)
        layout.addWidget(self.importButton)
        layout.addWidget(self.table)

    def _connectSignals(self):
        """Signal when button is clicked"""
        self.importButton.clicked.connect(self._onImportClicked)
        self.categoryDelegate.categoryChosen.connect(self.categoryChosen)

    def _onImportClicked(self):
        """Action when file button is clicked"""
        logger.info("User clicked import button")
        filePath = QFileDialog.getOpenFileName(
            self, "Select PDF File", "", "PDF Files (*.pdf)"
        )[0]

        if filePath:
            logger.info("Selected PDF file for import", extra={"filePath": filePath})
            self.importClicked.emit(filePath)

    def setCategories(self, categories: list[Category]):
        """Set the categories the user can choose

        Parameters
        ----------
        categories : list[Category]
            All the categories
        """
        self.categoryDelegate.categories = categories

    def updateCategory(self, label: str, categoryName: str):
        """Show a new category on all the transactions with a given label

        Parameters
        ----------
        label : str
            Label of the transactions to update
        categoryName : str
            Name of the category
        """
        for row in range(self.model.rowCount()):
            if self.model.item(row, self.LABEL_COLUMN).text() == label:
                self.model.item(row, self.CATEGORY_COLUMN).setText(categoryName)

    def setTransactions(self, transactions: list[Transaction]):
        """Fill table with imported transactions

        Parameters
        ----------
        transactions : list[Transaction]
            Newly imported transactions
        """
        self.model.setRowCount(0)

        for t in transactions:
            row = [
                QStandardItem(str(t.date)),
                QStandardItem(str(t.account)),
                QStandardItem(t.label),
                QStandardItem(f"{t.amount:.2f}"),
                QStandardItem(getattr(t, "category", "")),
            ]

            for item in row[: self.CATEGORY_COLUMN]:
                item.setEditable(False)
            row[self.CATEGORY_COLUMN].setToolTip("Double-click to choose a category")

            self.model.appendRow(row)

    def refresh(self, transactions: list[Transaction]):
        """Refresh the view

        Parameters
        ----------
        transactions : list[Transaction]
            Transactions to display
        """
        self.setTransactions(transactions=transactions)
