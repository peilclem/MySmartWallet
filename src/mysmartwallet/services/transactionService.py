import logging

from mysmartwallet.database.CategoryRepository import CategoryRepository
from mysmartwallet.database.LabelCategoryRepository import LabelCategoryRepository
from mysmartwallet.database.TransactionRepository import TransactionRepository
from mysmartwallet.models.transaction import Transaction
from mysmartwallet.utils.enums import EnumCategoryType

logger = logging.getLogger(__name__)


class TransactionService:
    """Holds the services like checking if transaction is valid, do categorization, etc."""

    def __init__(
        self,
        transactionRepository: TransactionRepository,
        categoryRepository: CategoryRepository,
        labelCategoryRepository: LabelCategoryRepository,
    ) -> None:
        """Initialize TransactionService

        Parameters
        ----------
        transactionRepository : TransactionRepository
            TransactionRepository that manages connection with transaction table
        categoryRepository : CategoryRepository
            CategoryRepository that manages connection with category table
        labelCategoryRepository : LabelCategoryRepository
            Repository holding the label - category associations of the user
        """
        self.transactionRepository = transactionRepository
        self.categoryRepository = categoryRepository
        self.labelCategoryRepository = labelCategoryRepository

    def importTransactions(self, transactions: list[Transaction]) -> None:
        """Clean transaction labels

        Parameters
        ----------
        transactions : list[Transaction]
            List of all transactions that just got parsed
        """
        logger.info("Importing transactions", extra={"count": len(transactions)})

        associations = self.labelCategoryRepository.getAll()
        cleanedTransactions = []
        for t in transactions:
            if not self.isValidTransaction(t):
                continue
            t = self._normalizeTransaction(t)
            t.category = self._categorizeTransaction(t, associations)
            cleanedTransactions.append(t)

        self.transactionRepository.addMany(cleanedTransactions)

    def associateLabel(self, label: str, categoryName: str) -> None:
        """Save a label - category association chosen by the user

        It applies to the transactions already saved with this label, and to the
        ones imported later.

        Parameters
        ----------
        label : str
            Label of the transactions
        categoryName : str
            Name of the category

        Raises
        ------
        ValueError
            if the category does not exist
        """
        categoryId = self.categoryRepository.getIdByName(categoryName)
        if categoryId is None:
            raise ValueError(f"Unknown category: {categoryName}")

        self.labelCategoryRepository.save(label, categoryId)
        self.transactionRepository.updateCategoryByLabel(label, categoryName)

    def isValidTransaction(self, transaction: Transaction) -> bool:
        """Check if amount is not null

        Parameters
        ----------
        transaction : Transaction
            Transaction to check

        Returns
        -------
        bool
            if transaction is not null
        """
        return transaction.amount != 0

    def _normalizeTransaction(self, transaction: Transaction) -> Transaction:
        """Clean transaction labels

        Parameters
        ----------
        transaction : Transaction
            transaction to clean

        Returns
        -------
        Transaction
            Cleaned transaction
        """
        transaction.label = transaction.label.strip()
        textToRemove = ["CARTE 1685", "CARTE 7581"]
        for text in textToRemove:
            if text in transaction.label.upper():
                transaction.label = transaction.label.upper().replace(text, "").strip()
        return transaction

    def _categorizeTransaction(
        self, transaction: Transaction, associations: dict[str, str]
    ) -> str:
        """Use the category the user associated with the label, if any

        Parameters
        ----------
        transaction : Transaction
            transaction to categorize
        associations : dict[str, str]
            Category name of each known label

        Returns
        -------
        str
            Associated category, or the category type matching the sign of the amount
        """
        return associations.get(
            transaction.label, EnumCategoryType.fromAmount(transaction.amount)
        )
