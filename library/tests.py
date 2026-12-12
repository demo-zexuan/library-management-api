"""
API tests for the library management system.

@author zexuan.peng
@created 2026-12-12
"""

from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Author, Book, Category, Loan, Member

User = get_user_model()


class LibraryAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="admin", password="admin123", email="admin@example.com"
        )
        self.client.force_authenticate(self.user)

        self.category = Category.objects.create(name="Technology")
        self.author = Author.objects.create(name="Robert C. Martin")
        self.book = Book.objects.create(
            isbn="9780132350884",
            title="Clean Code",
            category=self.category,
            total_copies=2,
            available_copies=2,
        )
        self.book.authors.add(self.author)

        self.member_user = User.objects.create_user(
            username="alice", password="demo12345"
        )
        self.member = Member.objects.create(
            user=self.member_user, member_no="M001", max_borrow_limit=5
        )

    def borrow(self, book=None, member=None, **overrides):
        payload = {
            "book": (book or self.book).pk,
            "member": (member or self.member).pk,
            **overrides,
        }
        return self.client.post(reverse("loan-list"), payload, format="json")

    def test_book_list_supports_search_and_filters(self):
        response = self.client.get(reverse("book-list"), {"search": "Clean"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(reverse("book-list"), {"available": "true"})
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(reverse("book-list"), {"category": self.category.pk})
        self.assertEqual(response.data["count"], 1)

    def test_create_book_initializes_available_copies(self):
        payload = {
            "isbn": "978-0-13-235088-5",
            "title": "Refactoring",
            "authors": [self.author.pk],
            "category": self.category.pk,
            "total_copies": 3,
        }
        response = self.client.post(reverse("book-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["available_copies"], 3)
        self.assertEqual(response.data["author_names"], ["Robert C. Martin"])
        self.assertEqual(response.data["isbn"], "9780132350885")

    def test_create_book_rejects_normalized_duplicate_isbn(self):
        payload = {
            "isbn": "978-0-13-235088-4",
            "title": "Duplicate ISBN",
            "authors": [self.author.pk],
            "total_copies": 1,
        }
        response = self.client.post(reverse("book-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("isbn", response.data)

    def test_borrow_book_decrements_inventory(self):
        response = self.borrow()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Loan.Status.BORROWED)
        self.assertIsNotNone(response.data["due_at"])

        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 1)
        self.assertEqual(Loan.objects.filter(returned_at__isnull=True).count(), 1)

    def test_cannot_borrow_when_no_copies_are_available(self):
        self.book.available_copies = 0
        self.book.save(update_fields=["available_copies"])

        response = self.borrow()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("book", response.data)

    def test_cannot_exceed_member_borrow_limit(self):
        self.member.max_borrow_limit = 1
        self.member.save(update_fields=["max_borrow_limit"])
        second_book = Book.objects.create(
            isbn="9780134757599",
            title="Refactoring",
            category=self.category,
            total_copies=1,
            available_copies=1,
        )

        self.assertEqual(self.borrow().status_code, status.HTTP_201_CREATED)
        response = self.borrow(book=second_book)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("member", response.data)

    def test_cannot_borrow_same_book_twice(self):
        self.assertEqual(self.borrow().status_code, status.HTTP_201_CREATED)
        response = self.borrow()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("book", response.data)

    def test_return_book_restores_inventory(self):
        borrow_response = self.borrow()
        loan_id = borrow_response.data["id"]

        response = self.client.post(reverse("loan-return", args=[loan_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data["returned_at"])
        self.assertEqual(response.data["status"], Loan.Status.RETURNED)

        self.book.refresh_from_db()
        self.assertEqual(self.book.available_copies, 2)

        response = self.client.post(reverse("loan-return", args=[loan_id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_total_copies_keeps_borrowed_count(self):
        self.borrow()
        response = self.client.patch(
            reverse("book-detail", args=[self.book.pk]),
            {"total_copies": 3},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["available_copies"], 2)

    def test_member_create_creates_linked_user(self):
        payload = {
            "member_no": "M002",
            "username": "newmember",
            "password": "secret123",
            "email": "newmember@example.com",
            "first_name": "New",
            "last_name": "Member",
        }
        response = self.client.post(reverse("member-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["username"], "newmember")
        self.assertNotIn("password", response.data)

        user = User.objects.get(username="newmember")
        self.assertTrue(user.check_password("secret123"))
        self.assertEqual(user.member.member_no, "M002")

    def test_anonymous_user_cannot_write(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            reverse("book-list"),
            {
                "isbn": "9780201616224",
                "title": "The Pragmatic Programmer",
                "authors": [self.author.pk],
                "total_copies": 1,
            },
            format="json",
        )
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_delete_book_with_loan_history_is_blocked(self):
        self.borrow()
        response = self.client.delete(reverse("book-detail", args=[self.book.pk]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_loan_status_filter_returns_overdue_loans(self):
        now = timezone.now()
        Loan.objects.create(
            book=self.book,
            member=self.member,
            borrowed_at=now - timedelta(days=40),
            due_at=now - timedelta(days=10),
        )
        self.book.available_copies = 1
        self.book.save(update_fields=["available_copies"])

        response = self.client.get(reverse("loan-list"), {"status": "overdue"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertTrue(response.data["results"][0]["is_overdue"])

        response = self.client.get(reverse("loan-list"), {"status": "returned"})
        self.assertEqual(response.data["count"], 0)


class SeedDataCommandTests(TestCase):
    def run_seed(self, *args):
        output = StringIO()
        call_command("seed_data", *args, stdout=output)
        return output.getvalue()

    def counts(self):
        return (
            Category.objects.count(),
            Author.objects.count(),
            Book.objects.count(),
            Member.objects.count(),
            Loan.objects.count(),
        )

    def test_seed_data_is_idempotent(self):
        self.run_seed()
        first_counts = self.counts()
        self.run_seed()

        self.assertEqual(self.counts(), first_counts)
        self.assertEqual(Book.objects.get(isbn="9787536692930").available_copies, 4)
        self.assertTrue(
            User.objects.filter(username="admin", is_superuser=True).exists()
        )

    def test_seed_data_reset_recreates_demo_data(self):
        self.run_seed()
        expected_counts = self.counts()
        self.run_seed("--reset")

        self.assertEqual(self.counts(), expected_counts)
        self.assertEqual(Book.objects.get(isbn="9787536692930").available_copies, 4)
