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


class EnumCategory(StrEnum):
    """Default categories, added to the database when it has none"""

    DEPENSES_COURANTES = "Dépenses courantes"
    EAU = "Eau"
    ELECTRICITE = "Électricité"
    COURSES = "Courses"
    INTERNET = "Internet"
    TELEPHONE = "Téléphone"
    LOGEMENT = "Logement"
    LOYER = "Loyer"
    LOISIRS = "Loisirs"
    RESTAURANT = "Restaurant"
    CINEMA = "Cinéma"
    REVENUS = "Revenus"
    SALAIRE = "Salaire"
    REMBOURSEMENT = "Remboursement"
    VIREMENT_INTERNE = "Virement interne"


class EnumAccountType(StrEnum):
    """Type of a bank account, shared by all the parsers"""

    COMPTE_COURANT = "Compte Courant"
    LIVRET_A = "Livret A"
    LDDS = "LDDS"
    LIVRET_JEUNE = "Livret JEUNE"
    UNKNOWN = "Unknown Account"
