"""Run with: uv run python -m unittest tests.testCategorization"""

import os
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QComboBox

from mysmartwallet.controllers.transactionController import TransactionController
from mysmartwallet.database.CategoryRepository import CategoryRepository
from mysmartwallet.database.createDatabase import createDatabase
from mysmartwallet.database.DatabaseManager import DatabaseManager
from mysmartwallet.database.LabelCategoryRepository import LabelCategoryRepository
from mysmartwallet.database.TransactionRepository import TransactionRepository
from mysmartwallet.models.category import Category
from mysmartwallet.models.transaction import Transaction
from mysmartwallet.services.transactionService import TransactionService
from mysmartwallet.utils.enums import EnumCategory, EnumCategoryType
from mysmartwallet.views.transactionWidget import TransactionWidget


def makeTransaction(label: str, amount: float = -10.0) -> Transaction:
    return Transaction(date(2026, 1, 2), amount, label, "Compte Courant", "-")


class CategorizationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dbPath = Path(folder.name) / "data" / "test.db"

    def open(self):
        """Open the database as the app does at startup"""
        self.db = DatabaseManager(self.dbPath)
        self.addCleanup(self.db.close)
        self.transactions = TransactionRepository(self.db)
        self.categories = CategoryRepository(self.db)
        self.associations = LabelCategoryRepository(self.db)
        self.service = TransactionService(
            self.transactions, self.categories, self.associations
        )

    def savedCategories(self) -> dict[str, str]:
        return {t.label: t.category for t in self.transactions.getAll()}

    def checkAssociationFlow(self):
        self.service.importTransactions(
            [makeTransaction("SHOP A"), makeTransaction("PAY", 5.0)]
        )
        self.assertEqual(self.savedCategories(), {"SHOP A": "Expense", "PAY": "Income"})

        # Applies to saved transactions, then to new ones after a restart
        self.service.associateLabel("SHOP A", EnumCategory.LOISIRS)
        self.service.associateLabel("SHOP A", EnumCategory.COURSES)
        self.assertEqual(self.savedCategories(), {"SHOP A": "Courses", "PAY": "Income"})
        self.open()
        self.service.importTransactions([makeTransaction(" SHOP A ")])
        self.assertEqual(
            [t.category for t in self.transactions.getAll() if t.label == "SHOP A"],
            ["Courses", "Courses"],
        )
        self.assertEqual(self.associations.getAll(), {"SHOP A": "Courses"})

    def testNewDatabase(self):
        self.open()
        self.checkAssociationFlow()

    def testExistingDatabaseWithoutCategories(self):
        """Database created before the default categories were added"""
        con = createDatabase(self.dbPath)
        con.execute("DELETE FROM Categories")
        con.execute("DELETE FROM Users")
        con.commit()
        con.close()
        self.open()
        self.checkAssociationFlow()

    def testLegacyDatabase(self):
        """Database storing the category as text, without category tables"""
        self.dbPath.parent.mkdir()
        con = sqlite3.connect(self.dbPath)
        con.execute(
            "CREATE TABLE Transactions (Date DATE, Account_id TEXT, Label TEXT,"
            " Amount REAL, Category TEXT)"
        )
        con.commit()
        con.close()
        self.open()
        self.checkAssociationFlow()

    def testDefaultCategoriesAddedOnce(self):
        self.open()
        names = [c.name for c in self.categories.getAllCategories()]
        self.assertCountEqual(names, list(EnumCategory))

        self.categories.removeCategory(self.categories.getIdByName("Cinéma"))
        self.open()
        self.assertIsNone(self.categories.getIdByName("Cinéma"))

    def testCategoryRepository(self):
        self.open()
        parentId = self.categories.getIdByName("Loisirs")
        category = Category("Sport", parentId, EnumCategoryType.EXPENSE, 1)
        category.id = self.categories.addCategory(category)
        self.assertEqual(self.categories.getCategoryById(category.id), category)
        self.assertIsNone(self.categories.getCategoryById(-1))

    def testUnknownCategory(self):
        self.open()
        with self.assertRaises(ValueError):
            self.service.associateLabel("SHOP A", "Nope")
        self.assertEqual(self.associations.getAll(), {})

    def testChooseCategoryInTable(self):
        app = QApplication.instance() or QApplication([])
        self.open()
        self.service.importTransactions(
            [makeTransaction(x) for x in ("SHOP A", "SHOP B", "SHOP A")]
        )
        view = TransactionWidget()
        controller = TransactionController(  # noqa: F841
            view, None, self.service, self.transactions, self.categories
        )
        view.show()

        self.assertFalse(view.model.item(0, view.LABEL_COLUMN).isEditable())
        view.table.edit(view.model.index(0, view.CATEGORY_COLUMN))
        editor = view.table.findChild(QComboBox)
        self.assertEqual(editor.currentIndex(), -1)
        editor.setCurrentIndex(editor.findData("Courses"))
        editor.activated.emit(editor.currentIndex())
        app.processEvents()

        shown = [
            (view.model.item(r, 2).text(), view.model.item(r, 4).text())
            for r in range(3)
        ]
        self.assertCountEqual(
            shown, [("SHOP A", "Courses"), ("SHOP B", "Expense"), ("SHOP A", "Courses")]
        )
        self.assertEqual(
            self.savedCategories(), {"SHOP A": "Courses", "SHOP B": "Expense"}
        )


if __name__ == "__main__":
    unittest.main()
