"""
Database models for the library management system.

@author zexuan.peng
@created 2026-12-12
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Abstract base model that tracks creation and update times."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(TimeStampedModel):
    """A book category such as literature or technology."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Author(TimeStampedModel):
    """An author who can be linked to multiple books."""

    name = models.CharField(max_length=120)
    nationality = models.CharField(max_length=80, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    bio = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Book(TimeStampedModel):
    """A book title and its inventory information."""

    isbn = models.CharField(max_length=17, unique=True)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200, blank=True)
    authors = models.ManyToManyField(Author, related_name="books")
    category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="books",
    )
    publisher = models.CharField(max_length=150, blank=True)
    published_at = models.DateField(null=True, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} ({self.isbn})"

    @property
    def is_available(self):
        return self.available_copies > 0

    def clean(self):
        super().clean()
        if self.total_copies < 1:
            raise ValidationError({"total_copies": "Total copies must be at least 1."})
        if self.available_copies > self.total_copies:
            raise ValidationError(
                {"available_copies": "Available copies cannot exceed total copies."}
            )


class Member(TimeStampedModel):
    """A library member linked to a Django user account."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="member",
    )
    member_no = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    max_borrow_limit = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["member_no"]

    def __str__(self):
        return f"{self.member_no} - {self.user.get_username()}"

    @property
    def active_loans(self):
        return self.loans.filter(returned_at__isnull=True)

    def can_borrow(self):
        """Return True when the member may start another loan."""
        return (
            self.is_active
            and self.user.is_active
            and self.active_loans.count() < self.max_borrow_limit
        )


class Loan(TimeStampedModel):
    """A borrowing record for one book copy."""

    class Status(models.TextChoices):
        BORROWED = "borrowed", "Borrowed"
        RETURNED = "returned", "Returned"

    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="loans")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="loans")
    borrowed_at = models.DateTimeField(default=timezone.now)
    due_at = models.DateTimeField()
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-borrowed_at"]
        indexes = [
            models.Index(fields=["member", "returned_at"]),
            models.Index(fields=["book", "returned_at"]),
        ]

    def __str__(self):
        return f"{self.book.title} -> {self.member.member_no} ({self.status})"

    @property
    def status(self):
        if self.returned_at is not None:
            return self.Status.RETURNED
        return self.Status.BORROWED

    @property
    def is_overdue(self):
        return self.returned_at is None and self.due_at < timezone.now()

    @property
    def days_overdue(self):
        if not self.is_overdue:
            return 0
        return max(1, (timezone.now() - self.due_at).days)
