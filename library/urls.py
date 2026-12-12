"""
URL routes for the library API.

@author zexuan.peng
@created 2026-12-12
"""

from rest_framework.routers import DefaultRouter

from .views import (
    AuthorViewSet,
    BookViewSet,
    CategoryViewSet,
    LoanViewSet,
    MemberViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("authors", AuthorViewSet, basename="author")
router.register("books", BookViewSet, basename="book")
router.register("members", MemberViewSet, basename="member")
router.register("loans", LoanViewSet, basename="loan")

urlpatterns = router.urls
