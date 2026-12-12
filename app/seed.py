"""Dữ liệu mẫu cho BOOKSHOP: 1 ADMIN, 5 USER, 8 danh mục, 33 sách và 12 đơn hàng.

Dùng chung cho script ``scripts/seed_database.py`` và cho test kiểm tra dữ liệu mẫu.
"""
from app.repositories import book_repository, category_repository, order_repository, user_repository
from app.services.auth_service import hash_password

ADMIN = {"username": "admin", "email": "admin@bookshop.vn", "password": "Admin@123", "full_name": "Quản trị viên"}

USERS = [
    {"username": "user1", "email": "user1@bookshop.vn", "full_name": "Nguyễn Văn An"},
    {"username": "user2", "email": "user2@bookshop.vn", "full_name": "Trần Thị Bình"},
    {"username": "user3", "email": "user3@bookshop.vn", "full_name": "Lê Hoàng Cường"},
    {"username": "user4", "email": "user4@bookshop.vn", "full_name": "Phạm Thu Dung"},
    {"username": "user5", "email": "user5@bookshop.vn", "full_name": "Đỗ Minh Em"},
]
USER_PASSWORD = "User@1234"

CATEGORIES = [
    ("Văn học Việt Nam", "Tiểu thuyết, truyện ngắn và tản văn của các tác giả Việt Nam."),
    ("Văn học nước ngoài", "Tác phẩm kinh điển và đương đại được dịch sang tiếng Việt."),
    ("Kỹ năng sống", "Sách phát triển bản thân, giao tiếp và xây dựng thói quen."),
    ("Kinh tế - Kinh doanh", "Quản trị, khởi nghiệp và tài chính cá nhân."),
    ("Khoa học - Công nghệ", "Khoa học phổ thông và lập trình."),
    ("Thiếu nhi", "Truyện tranh và truyện thiếu nhi."),
    ("Lịch sử - Địa lý", "Lịch sử Việt Nam và thế giới."),
    ("Tâm lý - Triết học", "Tâm lý học và triết học dành cho người đọc phổ thông."),
]

# (tiêu đề, tác giả, giá (đồng), tồn kho, chỉ số danh mục, mô tả ngắn)
BOOKS = [
    ("Tôi thấy hoa vàng trên cỏ xanh", "Nguyễn Nhật Ánh", 98000, 25, 0, "Những ngày thơ ấu ở một làng quê miền Trung."),
    ("Cho tôi xin một vé đi tuổi thơ", "Nguyễn Nhật Ánh", 85000, 30, 0, "Hành trình trở về với tuổi thơ trong trẻo."),
    ("Mắt biếc", "Nguyễn Nhật Ánh", 92000, 18, 0, "Mối tình đơn phương của Ngạn dành cho Hà Lan."),
    ("Dế Mèn phiêu lưu ký", "Tô Hoài", 68000, 40, 0, "Cuộc phiêu lưu của chú dế mèn qua thế giới loài vật."),
    ("Số đỏ", "Vũ Trọng Phụng", 79000, 12, 0, "Tiểu thuyết trào phúng kinh điển của văn học Việt Nam."),
    ("Tắt đèn", "Ngô Tất Tố", 55000, 15, 0, "Bức tranh nông thôn Việt Nam trước Cách mạng."),
    ("Nhà giả kim", "Paulo Coelho", 79000, 50, 1, "Hành trình theo đuổi vận mệnh của cậu bé chăn cừu Santiago."),
    ("Rừng Na Uy", "Haruki Murakami", 125000, 14, 1, "Câu chuyện về tuổi trẻ, mất mát và tình yêu."),
    ("Trăm năm cô đơn", "Gabriel García Márquez", 149000, 9, 1, "Saga bảy thế hệ gia tộc Buendía."),
    ("Ông già và biển cả", "Ernest Hemingway", 62000, 22, 1, "Cuộc chiến bền bỉ của một ngư dân già với con cá kiếm khổng lồ."),
    ("Hoàng tử bé", "Antoine de Saint-Exupéry", 59000, 35, 1, "Chuyện cổ tích dành cho người lớn."),
    ("Đắc nhân tâm", "Dale Carnegie", 86000, 60, 2, "Nghệ thuật ứng xử và giao tiếp."),
    ("Thói quen nguyên tử", "James Clear", 139000, 28, 2, "Xây dựng thói quen tốt bằng những thay đổi nhỏ."),
    ("Sức mạnh của thói quen", "Charles Duhigg", 99000, 20, 2, "Vì sao thói quen hình thành và cách thay đổi chúng."),
    ("Nghĩ giàu làm giàu", "Napoleon Hill", 108000, 17, 2, "Mười ba nguyên tắc tư duy thành công."),
    ("Cha giàu cha nghèo", "Robert T. Kiyosaki", 89000, 45, 3, "Bài học tài chính cá nhân từ hai người cha."),
    ("Từ tốt đến vĩ đại", "Jim Collins", 135000, 11, 3, "Vì sao một số công ty vượt trội so với phần còn lại."),
    ("Khởi nghiệp tinh gọn", "Eric Ries", 115000, 13, 3, "Phương pháp xây dựng doanh nghiệp bằng thử nghiệm nhanh."),
    ("Quốc gia khởi nghiệp", "Dan Senor, Saul Singer", 145000, 8, 3, "Câu chuyện thần kỳ của nền kinh tế Israel."),
    ("Lược sử thời gian", "Stephen Hawking", 119000, 16, 4, "Từ Vụ Nổ Lớn đến các hố đen."),
    ("Vũ trụ trong vỏ hạt dẻ", "Stephen Hawking", 129000, 10, 4, "Vũ trụ học hiện đại cho người đọc phổ thông."),
    ("Clean Code", "Robert C. Martin", 320000, 7, 4, "Nguyên tắc viết mã sạch, dễ đọc, dễ bảo trì."),
    ("Automate the Boring Stuff with Python", "Al Sweigart", 280000, 6, 4, "Dùng Python để tự động hóa công việc lặp lại."),
    ("Totto-chan bên cửa sổ", "Tetsuko Kuroyanagi", 88000, 32, 5, "Ngôi trường đặc biệt của cô bé Totto-chan."),
    ("Doraemon tập 1", "Fujiko F. Fujio", 22000, 0, 5, "Chú mèo máy đến từ thế kỷ 22 (tạm hết hàng)."),
    ("Harry Potter và Hòn đá Phù thủy", "J.K. Rowling", 155000, 21, 5, "Năm đầu tiên của Harry ở trường Hogwarts."),
    ("Những cuộc phiêu lưu của Tom Sawyer", "Mark Twain", 72000, 19, 5, "Phiêu lưu của cậu bé nghịch ngợm bên bờ sông Mississippi."),
    ("Sapiens: Lược sử loài người", "Yuval Noah Harari", 199000, 24, 6, "Lịch sử loài người từ thời nguyên thủy đến nay."),
    ("Súng, vi trùng và thép", "Jared Diamond", 189000, 5, 6, "Vì sao các nền văn minh phát triển không đồng đều."),
    ("Việt Nam sử lược", "Trần Trọng Kim", 135000, 12, 6, "Bộ sử Việt Nam viết bằng chữ quốc ngữ."),
    ("Đi tìm lẽ sống", "Viktor E. Frankl", 76000, 26, 7, "Ý nghĩa cuộc sống từ trải nghiệm trong trại tập trung."),
    ("Thế giới của Sophie", "Jostein Gaarder", 169000, 9, 7, "Lịch sử triết học qua một cuốn tiểu thuyết."),
    ("Dám bị ghét", "Kishimi Ichiro, Koga Fumitake", 95000, 23, 7, "Tâm lý học Adler dưới dạng đối thoại."),
]

# (chỉ số user, [(tiêu đề, số lượng)], trạng thái, ngày đặt)
ORDERS = [
    (0, [("Nhà giả kim", 1), ("Đắc nhân tâm", 2)], "COMPLETED", "2026-10-05 09:15:00"),
    (0, [("Mắt biếc", 1)], "COMPLETED", "2026-10-20 14:40:00"),
    (1, [("Clean Code", 1)], "COMPLETED", "2026-11-02 10:05:00"),
    (1, [("Hoàng tử bé", 2), ("Totto-chan bên cửa sổ", 1)], "SHIPPING", "2026-11-28 16:30:00"),
    (2, [("Thói quen nguyên tử", 1)], "PENDING", "2026-12-05 08:50:00"),
    (2, [("Cha giàu cha nghèo", 1), ("Từ tốt đến vĩ đại", 1)], "COMPLETED", "2026-11-15 19:20:00"),
    (3, [("Sapiens: Lược sử loài người", 1)], "CANCELLED", "2026-11-10 11:00:00"),
    (3, [("Rừng Na Uy", 1), ("Ông già và biển cả", 1)], "PENDING", "2026-12-08 13:25:00"),
    (4, [("Dế Mèn phiêu lưu ký", 3)], "COMPLETED", "2026-09-25 17:45:00"),
    (4, [("Harry Potter và Hòn đá Phù thủy", 1)], "SHIPPING", "2026-12-02 09:35:00"),
    (0, [("Lược sử thời gian", 1)], "PENDING", "2026-12-10 20:10:00"),
    (1, [("Đi tìm lẽ sống", 2)], "COMPLETED", "2026-10-30 15:15:00"),
]

_TABLES_IN_DELETE_ORDER = ("order_items", "orders", "books", "categories", "users")


def reset_data(db):
    """Xóa toàn bộ dữ liệu (giữ nguyên cấu trúc bảng) và đặt lại bộ đếm id."""
    for table in _TABLES_IN_DELETE_ORDER:
        db.execute(f"DELETE FROM {table}")
    db.execute("DELETE FROM sqlite_sequence")
    db.commit()


def seed_database(db, reset=False):
    """Nạp dữ liệu mẫu. Trả về True nếu đã nạp, False nếu database đã có dữ liệu (và reset=False)."""
    if reset:
        reset_data(db)
    elif user_repository.count_customers(db) > 0 or book_repository.count_all(db) > 0:
        return False

    user_repository.create(db, ADMIN["username"], ADMIN["email"], hash_password(ADMIN["password"]), "ADMIN", ADMIN["full_name"])
    user_ids = []
    user_hash = hash_password(USER_PASSWORD)  # cùng mật khẩu mẫu nên chỉ cần băm một lần
    for u in USERS:
        user_ids.append(user_repository.create(db, u["username"], u["email"], user_hash, "USER", u["full_name"]))

    category_ids = [category_repository.create(db, name, desc) for name, desc in CATEGORIES]
    book_ids = {}
    for title, author, price, stock, cat_index, desc in BOOKS:
        book_ids[title] = book_repository.create(db, title, author, price, stock, desc, "", category_ids[cat_index])

    for user_index, lines, status, created_at in ORDERS:
        user_id = user_ids[user_index]
        total = 0
        priced = []
        for title, quantity in lines:
            book = book_repository.get_by_id(db, book_ids[title])
            priced.append((book, quantity))
            total += book.price * quantity
        user = user_repository.get_by_id(db, user_id)
        order_id = order_repository.create_order(
            db, user_id, user.full_name, "0912345678", "12 Phố Huế, Hai Bà Trưng, Hà Nội", total, status, created_at
        )
        for book, quantity in priced:
            order_repository.add_item(db, order_id, book.id, book.title, book.price, quantity)
            if status != "CANCELLED":  # đơn đã hủy được hoàn kho nên không trừ
                book_repository.decrease_stock(db, book.id, quantity)
    db.commit()
    return True
