import logging
import sqlite3
from pathlib import Path

from mysmartwallet.config.config import CONFIG
from mysmartwallet.utils.enums import EnumCategory, EnumCategoryType

logger = logging.getLogger(__name__)


# The app has a single user until users are managed in the database
DEFAULT_USER_ID = 1

# (type, parent category, sub-categories)
DEFAULT_CATEGORIES = [
    (
        EnumCategoryType.EXPENSE,
        EnumCategory.DEPENSES_COURANTES,
        [
            EnumCategory.EAU,
            EnumCategory.ELECTRICITE,
            EnumCategory.COURSES,
            EnumCategory.INTERNET,
            EnumCategory.TELEPHONE,
        ],
    ),
    (EnumCategoryType.EXPENSE, EnumCategory.LOGEMENT, [EnumCategory.LOYER]),
    (
        EnumCategoryType.EXPENSE,
        EnumCategory.LOISIRS,
        [EnumCategory.RESTAURANT, EnumCategory.CINEMA],
    ),
    (
        EnumCategoryType.INCOME,
        EnumCategory.REVENUS,
        [EnumCategory.SALAIRE, EnumCategory.REMBOURSEMENT],
    ),
    (EnumCategoryType.TRANSFER, EnumCategory.VIREMENT_INTERNE, []),
]


def _addDefaultData(cursor: sqlite3.Cursor):
    """Add the default user, and the default categories if there are none

    Parameters
    ----------
    cursor : sqlite3.Cursor
        Cursor on the database to fill
    """
    cursor.execute(
        "INSERT OR IGNORE INTO Users (User_id, Login, Name, Email) VALUES (?, ?, ?, ?)",
        (DEFAULT_USER_ID, "local", "Local user", "local"),
    )

    if cursor.execute("SELECT 1 FROM Categories LIMIT 1").fetchone():
        return

    query = """
    INSERT INTO Categories (Category_name, Parent_id, Type, User_id)
    VALUES (?, ?, ?, ?)
    """
    for categoryType, parent, children in DEFAULT_CATEGORIES:
        cursor.execute(query, (parent, None, categoryType, DEFAULT_USER_ID))
        parentId = cursor.lastrowid
        cursor.executemany(
            query,
            [(child, parentId, categoryType, DEFAULT_USER_ID) for child in children],
        )


def createDatabase(dbPath: Path = CONFIG.DB_PATH) -> sqlite3.Connection:
    """Create the missing tables of the database and add the default data

    Parameters
    ----------
    dbPath : Path, optional
        Path to the database file

    Returns
    -------
    sqlite3.Connection
        Open connection with the database
    """
    logger.debug("Creating database")
    dbPath.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(dbPath))
    cursor = con.cursor()

    # Tables de dimension
    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS Banks
            (Bank_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Bank_name TEXT NOT NULL
            )
    """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS Users
            (User_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Login TEXT NOT NULL UNIQUE,
            Name TEXT NOT NULL,
            Email TEXT NOT NULL UNIQUE
            )
    """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS Accounts
            (Account_id INTEGER PRIMARY KEY AUTOINCREMENT,
            User_id INTEGER NOT NULL,
            Bank_id INTEGER NOT NULL,
            Type TEXT NOT NULL, --Savings, C/C, crypto ...
            FOREIGN KEY (User_id) REFERENCES Users(User_id),
            FOREIGN KEY (Bank_id) REFERENCES Banks(Bank_id)

            )
    """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS AccountBalances
            (Account_id INTEGER NOT NULL,
            Date DATE NOT NULL,
            Balance REAL NOT NULL,
            FOREIGN KEY (Account_id) REFERENCES Accounts(Account_id),
            UNIQUE (Account_id, Date)
            )
        """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS Categories
            (Category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Category_name TEXT NOT NULL,
            Parent_id INTEGER,
            Type TEXT NOT NULL, --Income, Expense, Transfer
            User_id INTEGER NOT NULL,
            FOREIGN KEY (User_id) REFERENCES Users(User_id),
            FOREIGN KEY (Parent_id) REFERENCES Categories(Category_id),
            UNIQUE (Category_name, User_id)
            )
    """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS Transactions
            (Transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Date DATE NOT NULL,
            Account_id INTEGER NOT NULL,
            Label TEXT NOT NULL,
            Amount REAL NOT NULL,
            Category_id INTEGER,
            FOREIGN KEY (Account_id) REFERENCES Accounts(Account_id),
            FOREIGN KEY (Category_id) REFERENCES Categories(Category_id)
            )
    """
    )

    cursor.execute(
        """
            CREATE TABLE IF NOT EXISTS LabelCategoryMapping
            (Mapping_id INTEGER PRIMARY KEY AUTOINCREMENT,
            Label TEXT NOT NULL,
            Category_id INTEGER NOT NULL,
            User_id INTEGER NOT NULL,
            FOREIGN KEY (Category_id) REFERENCES Categories(Category_id),
            FOREIGN KEY (User_id) REFERENCES Users(User_id),
            UNIQUE (Label, Category_id, User_id)
            )
    """
    )

    _addDefaultData(cursor)

    # Commit the changes
    con.commit()

    return con


if __name__ == "__main__":
    createDatabase().close()
