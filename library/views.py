"""
REST API views for the library management system.

@author zexuan.peng
@created 2026-12-12
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from .models import Author, Book, Category, Loan, Member
from .serializers import (
    AuthorSerializer,
    BookSerializer,
    CategorySerializer,
    LoanSerializer,
    MemberSerializer,
    django_validation_detail,
)
from .services import return_loan


class ProtectedDestroyMixin:
    """Translate protected foreign-key errors into HTTP 400 responses."""

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise serializers.ValidationError(
                {
                    "detail": (
                        "This record is referenced by loan history and cannot "
                        "be deleted."
                    )
                }
            ) from exc


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    search_fields = ("name", "description")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)

    def get_queryset(self):
        return Category.objects.annotate(books_count=Count("books"))


class AuthorViewSet(viewsets.ModelViewSet):
    serializer_class = AuthorSerializer
    search_fields = ("name", "nationality", "bio")
    ordering_fields = ("name", "created_at")
    ordering = ("name",)

    def get_queryset(self):
        return Author.objects.annotate(books_count=Count("books"))


class BookViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    serializer_class = BookSerializer
    search_fields = ("title", "subtitle", "isbn", "authors__name", "publisher")
    ordering_fields = (
        "title",
        "published_at",
        "created_at",
        "available_copies",
        "total_copies",
    )
    ordering = ("title",)

    def get_queryset(self):
        queryset = Book.objects.select_related("category").prefetch_related("authors")
        params = self.request.query_params

        category_id = params.get("category")
        if category_id and category_id.isdigit():
            queryset = queryset.filter(category_id=category_id)

        author_id = params.get("author")
        if author_id and author_id.isdigit():
            queryset = queryset.filter(authors__id=author_id)

        available = params.get("available", "").lower()
        if available in {"true", "1"}:
            queryset = queryset.filter(available_copies__gt=0)
        elif available in {"false", "0"}:
            queryset = queryset.filter(available_copies=0)

        return queryset.distinct()


class MemberViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    serializer_class = MemberSerializer
    search_fields = (
        "member_no",
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__email",
        "phone",
    )
    ordering_fields = ("member_no", "joined_at", "max_borrow_limit")
    ordering = ("member_no",)

    def get_queryset(self):
        queryset = Member.objects.select_related("user").annotate(
            active_loan_count=Count("loans", filter=Q(loans__returned_at__isnull=True))
        )
        is_active = self.request.query_params.get("is_active", "").lower()
        if is_active in {"true", "1"}:
            queryset = queryset.filter(is_active=True)
        elif is_active in {"false", "0"}:
            queryset = queryset.filter(is_active=False)
        return queryset


class LoanViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = LoanSerializer
    search_fields = (
        "book__title",
        "book__isbn",
        "member__member_no",
        "member__user__username",
        "member__user__first_name",
        "member__user__last_name",
    )
    ordering_fields = ("borrowed_at", "due_at", "returned_at")
    ordering = ("-borrowed_at",)

    def get_queryset(self):
        queryset = Loan.objects.select_related("book", "member__user")
        params = self.request.query_params

        member_id = params.get("member")
        if member_id and member_id.isdigit():
            queryset = queryset.filter(member_id=member_id)

        book_id = params.get("book")
        if book_id and book_id.isdigit():
            queryset = queryset.filter(book_id=book_id)

        status = params.get("status", "").lower()
        if status == Loan.Status.BORROWED:
            queryset = queryset.filter(returned_at__isnull=True)
        elif status == Loan.Status.RETURNED:
            queryset = queryset.filter(returned_at__isnull=False)
        elif status == "overdue":
            queryset = queryset.filter(
                returned_at__isnull=True, due_at__lt=timezone.now()
            )

        return queryset

    @action(detail=True, methods=["post"], url_path="return", url_name="return")
    def return_book(self, request, pk=None):
        try:
            loan = return_loan(loan_id=pk)
        except Loan.DoesNotExist as exc:
            raise NotFound("Loan not found.") from exc
        except DjangoValidationError as exc:
            raise serializers.ValidationError(django_validation_detail(exc)) from exc

        return Response(self.get_serializer(loan).data)
