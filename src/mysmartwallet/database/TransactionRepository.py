import logging

from mysmartwallet.database.DatabaseManager import DatabaseManager
from mysmartwallet.models.transaction import Transaction
from mysmartwallet.utils.enums import EnumCategoryType

logger = logging.getLogger(__name__)


class TransactionRepository:
    """Object to manage connection with the transaction table in the database"""

    def __init__(self, db: DatabaseManager):
        """Initialize TransactionRepository

        Parameters
        ----------
        db : DatabaseManager
            database
        """
        self.db = db

    def _hasLegacyCategoryColumn(self) -> bool:
        """Check if the database stores the category as text

        Databases created before the Categories table have a Category column
        instead of Category_id.

        Returns
        -------
        bool
            True if the Transactions table has the old Category column
        """
        columns = self.db.fetchAll("PRAGMA table_info(Transactions)")
        return any(column[1].lower() == "category" for column in columns)

    def _insertQuery(self) -> str:
        """Get the insert query matching the layout of the Transactions table

        Category_id stays empty when no category has the given name.

        Returns
        -------
        str
            SQL query expecting date, account, label, amount and category name
        """
        if self._hasLegacyCategoryColumn():
            return """
            INSERT INTO Transactions
            (Date, Account_id, Label, Amount, Category)
            VALUES (?, ?, ?, ?, ?)
            """

        return """
        INSERT INTO Transactions
        (Date, Account_id, Label, Amount, Category_id)
        VALUES (?, ?, ?, ?,
            (SELECT Category_id FROM Categories WHERE Category_name = ? LIMIT 1))
        """

    def add(self, transaction: Transaction):
        """Add a new transaction to the database

        Parameters
        ----------
        transaction : Transaction
            Transaction to be added
        """
        query = self._insertQuery()
        logger.debug(
            "Adding transaction",
            extra={
                "date": transaction.date,
                "account": transaction.account,
                "label": transaction.label,
                "amount": transaction.amount,
                "category": getattr(transaction, "category", None),
            },
        )

        self.db.execute(
            query,
            (
                transaction.date,
                transaction.account,
                transaction.label,
                transaction.amount,
                transaction.category,
            ),
        )

        self.db.commit()

    def addMany(self, transactions: list[Transaction]):
        """Add multiple transactions to the database

        Parameters
        ----------
        transactions : list[Transaction]
            List of transactions to be added
        """
        query = self._insertQuery()
        logger.info(
            "Adding transactions in the database", extra={"count": len(transactions)}
        )

        data = [
            (
                transaction.date,
                transaction.account,
                transaction.label,
                transaction.amount,
                transaction.category,
            )
            for transaction in transactions
        ]

        self.db.executeMany(query, data)
        self.db.commit()

    def updateCategoryByLabel(self, label: str, categoryName: str):
        """Set the category of all the transactions with a given label

        Parameters
        ----------
        label : str
            Label of the transactions to update
        categoryName : str
            Name of the category
        """
        if self._hasLegacyCategoryColumn():
            query = "UPDATE Transactions SET Category = ? WHERE Label = ?"
        else:
            query = """
            UPDATE Transactions
            SET Category_id =
                (SELECT Category_id FROM Categories WHERE Category_name = ? LIMIT 1)
            WHERE Label = ?
            """
        self.db.execute(query, (categoryName, label))
        self.db.commit()

    def getAll(self):
        """Fetch all transactions from the database

        Returns
        -------
        list
            List of all transactions in the database
        """
        logger.debug("Getting all transactions from the database")

        if self._hasLegacyCategoryColumn():
            query = """
            SELECT Date, Account_id, Label, Amount, Category
            FROM Transactions
            ORDER BY Date DESC
            """
        else:
            query = """
            SELECT t.Date, t.Account_id, t.Label, t.Amount, c.Category_name
            FROM Transactions t
            LEFT JOIN Categories c ON c.Category_id = t.Category_id
            ORDER BY t.Date DESC
            """
        rows = self.db.fetchAll(query)

        # Without a category, fall back on the sign of the amount
        return [
            Transaction(
                date=row[0],
                account=row[1],
                label=row[2],
                amount=row[3],
                category=row[4] or EnumCategoryType.fromAmount(row[3]),
            )
            for row in rows
        ]


if __name__ == "__main__":
    fileTest = r"C:\Users\peill\Documents\Python_Scripts\MySmartWallet\data\Extrait2311.pdf"
    from mysmartwallet.config.config import CONFIG
    from mysmartwallet.models.parsers.cic import CICParser

    DB_PATH = CONFIG.DATA_DIR / "MySmartWallet.db"
    parser = CICParser()
    transactions = parser.parse(fileTest)
    repo = TransactionRepository(DatabaseManager(DB_PATH))
    repo.addMany(transactions)

    print(repo.getAll())
