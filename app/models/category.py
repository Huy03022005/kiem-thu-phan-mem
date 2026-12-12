"""Model danh mục sách."""
from dataclasses import dataclass

from app.models.base import row_get


@dataclass
class Category:
    id: int
    name: str
    description: str = ""
    book_count: int = 0  # chỉ có giá trị khi truy vấn kèm COUNT

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            book_count=row_get(row, "book_count", 0),
        )
