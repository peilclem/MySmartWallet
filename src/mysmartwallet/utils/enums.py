from enum import StrEnum


class EnumCategoryType(StrEnum):
    """Type of a category, as stored in the database"""

    EXPENSE = "Expense"
    INCOME = "Income"
    TRANSFER = "Transfer"

    @classmethod
    def fromAmount(cls, amount: float) -> EnumCategoryType:
        """Get the category type matching the sign of an amount

        Parameters
        ----------
        amount : float
            Amount of a transaction

        Returns
        -------
        EnumCategoryType
            EXPENSE if the amount is negative, INCOME otherwise
        """
        return cls.EXPENSE if amount < 0 else cls.INCOME


class EnumAccountType(StrEnum):
    """Type of a bank account, shared by all the parsers"""

    COMPTE_COURANT = "Compte Courant"
    LIVRET_A = "Livret A"
    LDDS = "LDDS"
    LIVRET_JEUNE = "Livret JEUNE"
    UNKNOWN = "Unknown Account"
