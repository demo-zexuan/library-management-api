"""
Business services for borrowing and returning books.

@author zexuan.peng
@created 2026-12-12
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Book, Loan, Member

DEFAULT_LOAN_PERIOD_DAYS = 30


@transaction.atomic
def borrow_book(*, book_id: int, member_id: int, due_at=None) -> Loan:
    """Create a loan after checking inventory and member eligibility."""
    book = Book.objects.select_for_update().get(pk=book_id)
    member = Member.objects.select_for_update().select_related("user").get(pk=member_id)
    now = timezone.now()

    if not member.is_active or not member.user.is_active:
        raise ValidationError(
            {"member": "This member is inactive and cannot borrow books."}
        )

    active_loan_count = Loan.objects.filter(
        member=member, returned_at__isnull=True
    ).count()
    if active_loan_count >= member.max_borrow_limit:
        raise ValidationError(
            {
                "member": (
                    f"Borrowing limit reached ({member.max_borrow_limit} active loans)."
                )
            }
        )

    if book.available_copies <= 0:
        raise ValidationError(
            {"book": "No copies of this book are currently available."}
        )

    if Loan.objects.filter(book=book, member=member, returned_at__isnull=True).exists():
        raise ValidationError(
            {"book": "This member already has an active loan for this book."}
        )

    if due_at is None:
        due_at = now + timedelta(days=DEFAULT_LOAN_PERIOD_DAYS)
    if due_at <= now:
        raise ValidationError({"due_at": "Due date must be in the future."})

    loan = Loan.objects.create(book=book, member=member, due_at=due_at)
    book.available_copies -= 1
    book.save(update_fields=["available_copies", "updated_at"])
    return loan


@transaction.atomic
def return_loan(*, loan_id: int) -> Loan:
    """Mark a loan as returned and put the copy back into inventory."""
    loan = Loan.objects.select_for_update().select_related("book").get(pk=loan_id)
    if loan.returned_at is not None:
        raise ValidationError({"detail": "This loan has already been returned."})

    loan.returned_at = timezone.now()
    loan.save(update_fields=["returned_at", "updated_at"])

    book = Book.objects.select_for_update().get(pk=loan.book_id)
    if book.available_copies < book.total_copies:
        book.available_copies += 1
        book.save(update_fields=["available_copies", "updated_at"])
    return loan
