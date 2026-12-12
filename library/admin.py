"""
Django admin configuration for the library models.

@author zexuan.peng
@created 2026-12-12
"""

from django.contrib import admin

from .models import Author, Book, Category, Loan, Member


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("name", "nationality", "birth_date")
    search_fields = ("name", "nationality")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "isbn",
        "category",
        "total_copies",
        "available_copies",
    )
    list_filter = ("category",)
    search_fields = ("title", "isbn", "authors__name")
    filter_horizontal = ("authors",)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = (
        "member_no",
        "user",
        "max_borrow_limit",
        "is_active",
        "joined_at",
    )
    list_filter = ("is_active",)
    search_fields = ("member_no", "user__username", "user__email")
    autocomplete_fields = ("user",)


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "book",
        "member",
        "borrowed_at",
        "due_at",
        "returned_at",
    )
    list_filter = ("returned_at",)
    search_fields = ("book__title", "book__isbn", "member__member_no")
    autocomplete_fields = ("book", "member")
    date_hierarchy = "borrowed_at"
