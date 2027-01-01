from mysmartwallet.database.DatabaseManager import DatabaseManager
from mysmartwallet.models.category import Category
from mysmartwallet.utils.enums import EnumCategoryType


class CategoryRepository:
    """Object to manage connection with the category table in the database"""

    COLUMNS = "Category_id, Category_name, Parent_id, Type, User_id"

    def __init__(self, dbManager: DatabaseManager) -> None:
        """Initialize CategoryRepository

        Parameters
        ----------
        dbManager : DatabaseManager
            database
        """
        self.dbManager = dbManager

    def _toCategory(self, row: tuple) -> Category:
        """Build a category from a row of the Categories table

        Parameters
        ----------
        row : tuple
            Values in the same order as COLUMNS

        Returns
        -------
        Category
            Category stored in the row
        """
        return Category(
            id=row[0],
            name=row[1],
            parentId=row[2],
            type=EnumCategoryType(row[3]),
            userId=row[4],
        )

    def getCategoryById(self, categoryId: int) -> Category | None:
        """Retrieve a category by its ID from the database."""
        query = f"SELECT {self.COLUMNS} FROM Categories WHERE Category_id = ?"
        row = self.dbManager.execute(query, (categoryId,)).fetchone()
        return self._toCategory(row) if row else None

    def getIdByName(self, categoryName: str) -> int | None:
        """Retrieve a category ID by its name from the database."""
        query = """SELECT Category_id FROM Categories WHERE Category_name = ?"""
        row = self.dbManager.execute(query, (categoryName,)).fetchone()
        return row[0] if row else None

    def getAllCategories(self) -> list[Category]:
        """Retrieve all categories from the database."""
        query = f"SELECT {self.COLUMNS} FROM Categories ORDER BY Category_id"
        return [self._toCategory(row) for row in self.dbManager.fetchAll(query)]

    def addCategory(self, category: Category) -> int:
        """Add a new category to the database and return its ID."""
        query = """
        INSERT INTO Categories
        (Category_name, Parent_id, Type, User_id)
        VALUES (?, ?, ?, ?)
        """
        cursor = self.dbManager.execute(
            query,
            (
                category.name,
                category.parentId,
                category.type,
                category.userId,
            ),
        )
        self.dbManager.commit()
        return cursor.lastrowid

    def removeCategory(self, categoryId: int) -> None:
        """Delete a category from the database by its ID."""
        query = """DELETE FROM Categories WHERE Category_id = ?"""
        self.dbManager.execute(query, (categoryId,))
        self.dbManager.commit()
