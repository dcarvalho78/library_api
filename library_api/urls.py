from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token
from catalog.views import AuthorViewSet, BookViewSet, ReviewViewSet, LoanBorrowAPIView, LoanReturnAPIView

router = DefaultRouter()
router.register(r"authors", AuthorViewSet, basename="author")
router.register(r"books", BookViewSet, basename="book")
router.register(r"reviews", ReviewViewSet, basename="review")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/auth/token/", obtain_auth_token, name="obtain-token"),      # Token Authentication
    path("api/loans/borrow/", LoanBorrowAPIView.as_view(), name="borrow"),  # APIView (requirement 4)
    path("api/loans/<int:pk>/return/", LoanReturnAPIView.as_view(), name="return-loan"),
   
]
