"""
Seed the database with demo data for the library management system.

@author zexuan.peng
@created 2026-12-12
"""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from library.models import Author, Book, Category, Loan, Member

User = get_user_model()

CATEGORIES = [
    {"name": "文学", "description": "小说、散文与诗歌。"},
    {"name": "科技", "description": "软件工程与计算机科学。"},
    {"name": "历史", "description": "世界史与中国史。"},
    {"name": "经济管理", "description": "管理、经济与金融。"},
    {"name": "艺术", "description": "视觉艺术、音乐与设计。"},
]

AUTHORS = [
    {
        "name": "刘慈欣",
        "nationality": "中国",
        "birth_date": date(1963, 6, 23),
        "bio": "中国科幻作家，代表作《三体》。",
    },
    {
        "name": "余华",
        "nationality": "中国",
        "birth_date": date(1960, 4, 3),
        "bio": "中国当代作家，代表作《活着》。",
    },
    {
        "name": "村上春树",
        "nationality": "日本",
        "birth_date": date(1949, 1, 12),
        "bio": "日本小说家，代表作《挪威的森林》。",
    },
    {
        "name": "Robert C. Martin",
        "nationality": "美国",
        "birth_date": date(1952, 12, 5),
        "bio": "软件工程师，Clean Code 作者。",
    },
    {
        "name": "Yuval Noah Harari",
        "nationality": "以色列",
        "birth_date": date(1976, 2, 24),
        "bio": "历史学家，代表作《人类简史》。",
    },
    {
        "name": "吴军",
        "nationality": "中国",
        "birth_date": date(1967, 1, 1),
        "bio": "计算机科学家与科普作家。",
    },
    {
        "name": "东野圭吾",
        "nationality": "日本",
        "birth_date": date(1958, 2, 4),
        "bio": "日本推理小说作家，代表作《白夜行》。",
    },
    {
        "name": "Jane Austen",
        "nationality": "英国",
        "birth_date": date(1775, 12, 16),
        "bio": "英国小说家，代表作《傲慢与偏见》。",
    },
    {
        "name": "黄仁宇",
        "nationality": "美国",
        "birth_date": date(1918, 6, 25),
        "bio": "历史学家，代表作《万历十五年》。",
    },
]

BOOKS = [
    {
        "isbn": "9787536692930",
        "title": "三体",
        "authors": ["刘慈欣"],
        "category": "文学",
        "publisher": "重庆出版社",
        "published_at": date(2008, 1, 1),
        "total_copies": 5,
        "description": "地球文明与三体文明的故事。",
    },
    {
        "isbn": "9787506365437",
        "title": "活着",
        "authors": ["余华"],
        "category": "文学",
        "publisher": "作家出版社",
        "published_at": date(1993, 6, 1),
        "total_copies": 3,
        "description": "一个普通人在时代变迁中的一生。",
    },
    {
        "isbn": "9787532730155",
        "title": "挪威的森林",
        "authors": ["村上春树"],
        "category": "文学",
        "publisher": "上海译文出版社",
        "published_at": date(1987, 9, 4),
        "total_copies": 4,
        "description": "青春、爱情与成长的日本小说。",
    },
    {
        "isbn": "9780132350884",
        "title": "Clean Code",
        "authors": ["Robert C. Martin"],
        "category": "科技",
        "publisher": "Prentice Hall",
        "published_at": date(2008, 8, 1),
        "total_copies": 2,
        "description": "编写可维护代码的实践指南。",
    },
    {
        "isbn": "9780062316097",
        "title": "Sapiens",
        "authors": ["Yuval Noah Harari"],
        "category": "历史",
        "publisher": "Harper",
        "published_at": date(2011, 1, 1),
        "total_copies": 3,
        "description": "从动物到上帝的人类简史。",
    },
    {
        "isbn": "9787115279460",
        "title": "数学之美",
        "authors": ["吴军"],
        "category": "科技",
        "publisher": "人民邮电出版社",
        "published_at": date(2012, 5, 1),
        "total_copies": 4,
        "description": "用通俗语言介绍数学在信息技术中的应用。",
    },
    {
        "isbn": "9787544253994",
        "title": "白夜行",
        "authors": ["东野圭吾"],
        "category": "文学",
        "publisher": "南海出版公司",
        "published_at": date(1999, 8, 1),
        "total_copies": 3,
        "description": "跨越多年的日本推理小说。",
    },
    {
        "isbn": "9780141439518",
        "title": "Pride and Prejudice",
        "authors": ["Jane Austen"],
        "category": "文学",
        "publisher": "Penguin Classics",
        "published_at": date(1813, 1, 28),
        "total_copies": 2,
        "description": "英国经典爱情小说。",
    },
    {
        "isbn": "9787101046120",
        "title": "万历十五年",
        "authors": ["黄仁宇"],
        "category": "历史",
        "publisher": "中华书局",
        "published_at": date(1981, 1, 1),
        "total_copies": 3,
        "description": "从 1587 年切入的明代历史观察。",
    },
    {
        "isbn": "9787508660752",
        "title": "浪潮之巅",
        "authors": ["吴军"],
        "category": "科技",
        "publisher": "电子工业出版社",
        "published_at": date(2016, 6, 1),
        "total_copies": 3,
        "description": "讲述科技公司兴衰与产业规律。",
    },
]

MEMBERS = [
    {
        "member_no": "M2024001",
        "username": "alice",
        "password": "demo12345",
        "first_name": "Alice",
        "last_name": "Chen",
        "email": "alice@example.com",
        "phone": "13800000001",
    },
    {
        "member_no": "M2024002",
        "username": "bob",
        "password": "demo12345",
        "first_name": "Bob",
        "last_name": "Li",
        "email": "bob@example.com",
        "phone": "13800000002",
    },
    {
        "member_no": "M2024003",
        "username": "carol",
        "password": "demo12345",
        "first_name": "Carol",
        "last_name": "Wang",
        "email": "carol@example.com",
        "phone": "13800000003",
    },
    {
        "member_no": "M2024004",
        "username": "david",
        "password": "demo12345",
        "first_name": "David",
        "last_name": "Zhang",
        "email": "david@example.com",
        "phone": "13800000004",
    },
    {
        "member_no": "M2024005",
        "username": "emma",
        "password": "demo12345",
        "first_name": "Emma",
        "last_name": "Liu",
        "email": "emma@example.com",
        "phone": "13800000005",
    },
]

LOANS = [
    {
        "member_no": "M2024001",
        "isbn": "9787536692930",
        "borrowed_days_ago": 10,
        "returned_days_ago": None,
    },
    {
        "member_no": "M2024002",
        "isbn": "9780132350884",
        "borrowed_days_ago": 40,
        "returned_days_ago": None,
    },
    {
        "member_no": "M2024003",
        "isbn": "9787506365437",
        "borrowed_days_ago": 20,
        "returned_days_ago": 2,
    },
    {
        "member_no": "M2024004",
        "isbn": "9780062316097",
        "borrowed_days_ago": 35,
        "returned_days_ago": 3,
    },
    {
        "member_no": "M2024005",
        "isbn": "9787115279460",
        "borrowed_days_ago": 3,
        "returned_days_ago": None,
    },
    {
        "member_no": "M2024001",
        "isbn": "9787544253994",
        "borrowed_days_ago": 60,
        "returned_days_ago": 25,
    },
]


class Command(BaseCommand):
    help = "Create demo categories, authors, books, members, and loans."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing library data before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            self._reset()
            self.stdout.write("Existing library data deleted.")

        categories = self._seed_categories()
        authors = self._seed_authors()
        books = self._seed_books(categories, authors)
        members = self._seed_members()
        self._seed_admin()
        created_loans = self._seed_loans(books, members)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed complete: {len(categories)} categories, {len(authors)} authors, "
                f"{len(books)} books, {len(members)} members, "
                f"{created_loans} new loans."
            )
        )
        self.stdout.write("Admin login: admin / admin123")
        self.stdout.write("Member login: alice / demo12345")

    def _reset(self):
        member_user_ids = list(Member.objects.values_list("user_id", flat=True))
        Loan.objects.all().delete()
        Member.objects.all().delete()
        User.objects.filter(id__in=member_user_ids).delete()
        Book.objects.all().delete()
        Author.objects.all().delete()
        Category.objects.all().delete()

    def _seed_categories(self):
        categories = {}
        for item in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                name=item["name"], defaults={"description": item["description"]}
            )
            categories[category.name] = category
        return categories

    def _seed_authors(self):
        authors = {}
        for item in AUTHORS:
            author, _ = Author.objects.get_or_create(
                name=item["name"],
                defaults={
                    "nationality": item["nationality"],
                    "birth_date": item["birth_date"],
                    "bio": item["bio"],
                },
            )
            authors[author.name] = author
        return authors

    def _seed_books(self, categories, authors):
        books = {}
        for item in BOOKS:
            book, created = Book.objects.get_or_create(
                isbn=item["isbn"],
                defaults={
                    "title": item["title"],
                    "category": categories[item["category"]],
                    "publisher": item["publisher"],
                    "published_at": item["published_at"],
                    "total_copies": item["total_copies"],
                    "available_copies": item["total_copies"],
                    "description": item["description"],
                },
            )
            if created:
                book.authors.set([authors[name] for name in item["authors"]])
            books[book.isbn] = book
        return books

    def _seed_members(self):
        members = {}
        for item in MEMBERS:
            user, user_created = User.objects.get_or_create(
                username=item["username"],
                defaults={
                    "email": item["email"],
                    "first_name": item["first_name"],
                    "last_name": item["last_name"],
                },
            )
            if user_created:
                user.set_password(item["password"])
                user.save(update_fields=["password"])

            member, _ = Member.objects.get_or_create(
                member_no=item["member_no"],
                defaults={
                    "user": user,
                    "phone": item["phone"],
                },
            )
            members[member.member_no] = member
        return members

    def _seed_admin(self):
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@example.com",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("admin123")
            admin.save(update_fields=["password"])
        elif not (admin.is_staff and admin.is_superuser):
            admin.is_staff = True
            admin.is_superuser = True
            admin.save(update_fields=["is_staff", "is_superuser"])

    def _seed_loans(self, books, members):
        now = timezone.now()
        created_loans = 0
        for item in LOANS:
            book = books[item["isbn"]]
            member = members[item["member_no"]]

            if Loan.objects.filter(book=book, member=member).exists():
                continue

            borrowed_at = now - timedelta(days=item["borrowed_days_ago"])
            returned_at = None
            if item["returned_days_ago"] is not None:
                returned_at = now - timedelta(days=item["returned_days_ago"])

            Loan.objects.create(
                book=book,
                member=member,
                borrowed_at=borrowed_at,
                due_at=borrowed_at + timedelta(days=30),
                returned_at=returned_at,
            )

            if returned_at is None and book.available_copies > 0:
                book.available_copies -= 1
                book.save(update_fields=["available_copies", "updated_at"])

            created_loans += 1
        return created_loans
