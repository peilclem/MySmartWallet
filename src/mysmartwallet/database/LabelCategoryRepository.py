import logging

from mysmartwallet.database.createDatabase import DEFAULT_USER_ID
from mysmartwallet.database.DatabaseManager import DatabaseManager

logger = logging.getLogger(__name__)


class LabelCategoryRepository:
    """Manage connection with the LabelCategoryMapping table in the database"""

    def __init__(self, db: DatabaseManager, userId: int = DEFAULT_USER_ID):
        """Initialize LabelCategoryRepository

        Parameters
        ----------
        db : DatabaseManager
            database
        userId : int, optional
            ID of the user who owns the associations
        """
        self.db = db
        self.userId = userId

    def save(self, label: str, categoryId: int):
        """Associate a label with a category, replacing any previous association

        Parameters
        ----------
        label : str
            Label of the transactions
        categoryId : int
            ID of the category
        """
        logger.debug("Saving label association", extra={"categoryId": categoryId})
        cursor = self.db.execute(
            """
            UPDATE LabelCategoryMapping SET Category_id = ?
            WHERE Label = ? AND User_id = ?
            """,
            (categoryId, label, self.userId),
        )
        if cursor.rowcount == 0:
            self.db.execute(
                """
                INSERT INTO LabelCategoryMapping
                (Label, Category_id, User_id)
                VALUES (?, ?, ?)
                """,
                (label, categoryId, self.userId),
            )
        self.db.commit()

    def getAll(self) -> dict[str, str]:
        """Fetch all the associations of the user

        Returns
        -------
        dict[str, str]
            Category name of each label
        """
        query = """
        SELECT m.Label, c.Category_name
        FROM LabelCategoryMapping m
        JOIN Categories c ON c.Category_id = m.Category_id
        WHERE m.User_id = ?
        """
        return dict(self.db.execute(query, (self.userId,)).fetchall())
