"""
Serializers for the library REST API.

@author zexuan.peng
@created 2026-12-12
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Author, Book, Category, Loan, Member
from .services import borrow_book

User = get_user_model()


def django_validation_detail(exc: DjangoValidationError):
    """Convert a Django validation error into a DRF-compatible detail payload."""
    return getattr(exc, "message_dict", None) or {"non_field_errors": exc.messages}


class UserBriefSerializer(serializers.ModelSerializer):
    """Read-only summary of the Django user behind a member."""

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "email")


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = (
            "id",
            "name",
            "description",
            "books_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_books_count(self, obj):
        annotated = getattr(obj, "books_count", None)
        if annotated is not None:
            return annotated
        return obj.books.count()


class AuthorSerializer(serializers.ModelSerializer):
    books_count = serializers.SerializerMethodField()

    class Meta:
        model = Author
        fields = (
            "id",
            "name",
            "nationality",
            "birth_date",
            "bio",
            "books_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_books_count(self, obj):
        annotated = getattr(obj, "books_count", None)
        if annotated is not None:
            return annotated
        return obj.books.count()


class BookSerializer(serializers.ModelSerializer):
    isbn = serializers.CharField(max_length=17)
    authors = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Author.objects.all()
    )
    author_names = serializers.SerializerMethodField()
    category_name = serializers.SerializerMethodField()
    available_copies = serializers.IntegerField(read_only=True)
    is_available = serializers.BooleanField(read_only=True)

    class Meta:
        model = Book
        fields = (
            "id",
            "isbn",
            "title",
            "subtitle",
            "authors",
            "author_names",
            "category",
            "category_name",
            "publisher",
            "published_at",
            "total_copies",
            "available_copies",
            "description",
            "is_available",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "available_copies",
            "is_available",
            "created_at",
            "updated_at",
        )

    def get_author_names(self, obj):
        return [author.name for author in obj.authors.all()]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None

    def validate_isbn(self, value):
        normalized = value.replace("-", "").replace(" ", "").upper()
        if len(normalized) == 10:
            body, check = normalized[:-1], normalized[-1]
            if not body.isdigit() or not (check.isdigit() or check == "X"):
                raise serializers.ValidationError(
                    "ISBN-10 must contain nine digits and a digit or X check digit."
                )
        elif len(normalized) == 13:
            if not normalized.isdigit():
                raise serializers.ValidationError("ISBN-13 must contain only digits.")
        else:
            raise serializers.ValidationError(
                "ISBN must contain 10 or 13 digits (hyphens are allowed)."
            )

        queryset = Book.objects.filter(isbn=normalized)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A book with this ISBN already exists.")
        return normalized

    def validate_authors(self, value):
        if not value:
            raise serializers.ValidationError("A book must have at least one author.")
        return value

    def validate_total_copies(self, value):
        if value < 1:
            raise serializers.ValidationError("Total copies must be at least 1.")
        return value

    def create(self, validated_data):
        authors = validated_data.pop("authors", [])
        total_copies = validated_data.get("total_copies", 1)
        validated_data["available_copies"] = total_copies
        with transaction.atomic():
            book = Book.objects.create(**validated_data)
            book.authors.set(authors)
        return book

    def update(self, instance, validated_data):
        authors = validated_data.pop("authors", None)
        new_total = validated_data.get("total_copies", instance.total_copies)
        borrowed_copies = instance.total_copies - instance.available_copies

        if new_total < borrowed_copies:
            raise serializers.ValidationError(
                {
                    "total_copies": (
                        "Total copies cannot be less than the number of "
                        f"currently borrowed copies ({borrowed_copies})."
                    )
                }
            )

        validated_data["available_copies"] = new_total - borrowed_copies
        with transaction.atomic():
            book = super().update(instance, validated_data)
            if authors is not None:
                book.authors.set(authors)
        return book


class MemberSerializer(serializers.ModelSerializer):
    user = UserBriefSerializer(read_only=True)
    username = serializers.CharField(write_only=True, required=False)
    password = serializers.CharField(
        write_only=True, required=False, min_length=6, trim_whitespace=False
    )
    email = serializers.EmailField(write_only=True, required=False, allow_blank=True)
    first_name = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )
    last_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    active_loans_count = serializers.SerializerMethodField()

    class Meta:
        model = Member
        fields = (
            "id",
            "member_no",
            "user",
            "username",
            "password",
            "email",
            "first_name",
            "last_name",
            "phone",
            "address",
            "max_borrow_limit",
            "is_active",
            "joined_at",
            "active_loans_count",
        )
        read_only_fields = ("id", "joined_at", "active_loans_count")

    def get_active_loans_count(self, obj):
        annotated = getattr(obj, "active_loan_count", None)
        if annotated is not None:
            return annotated
        return obj.active_loans.count()

    def validate_username(self, value):
        queryset = User.objects.filter(username=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.user_id)
        if queryset.exists():
            raise serializers.ValidationError(
                "A user with this username already exists."
            )
        return value

    def validate(self, attrs):
        if self.instance is None:
            if not attrs.get("username"):
                raise serializers.ValidationError(
                    {"username": "This field is required when creating a member."}
                )
            if not attrs.get("password"):
                raise serializers.ValidationError(
                    {"password": "This field is required when creating a member."}
                )
        return attrs

    def create(self, validated_data):
        user_fields = {
            field: validated_data.pop(field, "")
            for field in ("email", "first_name", "last_name")
        }
        username = validated_data.pop("username")
        password = validated_data.pop("password")
        with transaction.atomic():
            user = User.objects.create_user(
                username=username, password=password, **user_fields
            )
            return Member.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        user_fields = {
            field: validated_data.pop(field)
            for field in ("username", "email", "first_name", "last_name")
            if field in validated_data
        }
        password = validated_data.pop("password", None)
        with transaction.atomic():
            user = instance.user
            for field, value in user_fields.items():
                setattr(user, field, value)
            if password:
                user.set_password(password)
            user.save()
            return super().update(instance, validated_data)


class LoanSerializer(serializers.ModelSerializer):
    book = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all())
    member = serializers.PrimaryKeyRelatedField(queryset=Member.objects.all())
    book_title = serializers.CharField(source="book.title", read_only=True)
    member_no = serializers.CharField(source="member.member_no", read_only=True)
    member_name = serializers.SerializerMethodField()
    due_at = serializers.DateTimeField(required=False)
    status = serializers.CharField(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    days_overdue = serializers.IntegerField(read_only=True)

    class Meta:
        model = Loan
        fields = (
            "id",
            "book",
            "book_title",
            "member",
            "member_no",
            "member_name",
            "borrowed_at",
            "due_at",
            "returned_at",
            "status",
            "is_overdue",
            "days_overdue",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "borrowed_at",
            "returned_at",
            "created_at",
            "updated_at",
        )

    def get_member_name(self, obj):
        return obj.member.user.get_full_name() or obj.member.user.get_username()

    def validate_due_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Due date must be in the future.")
        return value

    def create(self, validated_data):
        book = validated_data["book"]
        member = validated_data["member"]
        try:
            return borrow_book(
                book_id=book.pk,
                member_id=member.pk,
                due_at=validated_data.get("due_at"),
            )
        except DjangoValidationError as exc:
            raise serializers.ValidationError(django_validation_detail(exc)) from exc
