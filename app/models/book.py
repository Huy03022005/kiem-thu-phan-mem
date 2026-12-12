"""Model sách."""
from dataclasses import dataclass

from app.models.base import row_get


@dataclass
class Book:
    id: int
    title: str
    author: str
    price: int
    stock: int
    description: str = ""
    cover_image: str = ""
    category_id: int = 0
    category_name: str = ""  # có giá trị khi truy vấn JOIN với categories
    created_at: str = ""

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            price=row["price"],
            stock=row["stock"],
            description=row["description"],
            cover_image=row["cover_image"],
            category_id=row["category_id"],
            category_name=row_get(row, "category_name", ""),
            created_at=row["created_at"],
        )

    @property
    def in_stock(self):
        return self.stock > 0

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "price": self.price,
            "stock": self.stock,
            "description": self.description,
            "category_id": self.category_id,
            "category_name": self.category_name,
        }
