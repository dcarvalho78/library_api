# catalog/views.py
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework.decorators import action

from .models import Author, Book, Review, Loan
from .serializers import AuthorSerializer, BookSerializer, ReviewSerializer, LoanSerializer
from .permissions import IsAdminDeleteOnly, IsStaffOrReadOnly, IsOwnerOrReadOnly


class AuthorViewSet(viewsets.ModelViewSet):
    """
    CRUD for authors. Staff can write, others read. Only superuser can delete.
    """
    queryset = Author.objects.all().order_by("name")
    serializer_class = AuthorSerializer
    permission_classes = [IsAdminDeleteOnly & IsStaffOrReadOnly]
    search_fields = ["name"]
    ordering_fields = ["name"]


class BookViewSet(viewsets.ModelViewSet):
    """
    CRUD for books. Staff can create/update, only superuser can delete.
    """
    queryset = Book.objects.select_related("author").all().order_by("title")
    serializer_class = BookSerializer
    permission_classes = [IsAdminDeleteOnly & IsStaffOrReadOnly]
    filterset_fields = ["author", "isbn"]
    search_fields = ["title", "isbn", "author__name"]
    ordering_fields = ["title", "published_date"]

    @action(detail=True, methods=["get"], permission_classes=[AllowAny])
    def reviews(self, request, pk=None):
        qs = Review.objects.filter(book_id=pk)
        page = self.paginate_queryset(qs)
        ser = ReviewSerializer(page or qs, many=True, context={"request": request})
        return self.get_paginated_response(ser.data) if page else Response(ser.data)


class ReviewViewSet(viewsets.ModelViewSet):
    """
    Users can create one review per book; owners can edit/delete their own reviews.
    """
    queryset = Review.objects.select_related("book", "user").all()
    serializer_class = ReviewSerializer
    permission_classes = [IsOwnerOrReadOnly]
    filterset_fields = ["book", "user"]
    search_fields = ["content", "book__title", "user__username"]
    ordering_fields = ["created_at", "rating"]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAuthenticated(), IsOwnerOrReadOnly()]
        return super().get_permissions()


class LoanBorrowAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        """
        Borrow a book. Body: {"book": <id>, "due_at": "<iso>"}
        """
        ser = LoanSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)

        book = ser.validated_data["book"]
        if Loan.objects.filter(book=book, user=request.user, returned_at__isnull=True).exists():
            return Response({"error": {"code": 400, "message": "Active loan exists"}}, status=400)
        if book.available_copies < 1:
            return Response({"error": {"code": 400, "message": "No available copies"}}, status=400)

        book.available_copies -= 1
        book.save(update_fields=["available_copies"])
        loan = Loan.objects.create(book=book, user=request.user, due_at=ser.validated_data["due_at"])
        return Response(LoanSerializer(loan).data, status=status.HTTP_201_CREATED)


class LoanReturnAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk: int):
        """
        Return a loan by id (pk).
        """
        try:
            loan = Loan.objects.select_related("book").get(pk=pk)
        except Loan.DoesNotExist:
            return Response({"error": {"code": 404, "message": "Loan not found"}}, status=404)

        if loan.user_id != request.user.id:
            return Response({"error": {"code": 403, "message": "Not your loan"}}, status=403)
        if loan.returned_at:
            return Response({"error": {"code": 400, "message": "Already returned"}}, status=400)

        loan.returned_at = timezone.now()
        loan.save(update_fields=["returned_at"])
        loan.book.available_copies += 1
        loan.book.save(update_fields=["available_copies"])
        return Response(LoanSerializer(loan).data, status=200)
