from django.utils import timezone as dj_tz
from rest_framework import serializers
from .models import Author, Book, Review, Loan
import re

ISBN13_RE = re.compile(r"^\d{13}$")

class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ["id", "name", "bio"]

class BookSerializer(serializers.ModelSerializer):
    author_name = serializers.ReadOnlyField(source="author.name")

    class Meta:
        model = Book
        fields = [
            "id", "author", "author_name", "title", "isbn",
            "published_date", "total_copies", "available_copies"
        ]
        read_only_fields = ["available_copies"]

    def validate_isbn(self, value):
        if not ISBN13_RE.match(value):
            raise serializers.ValidationError("ISBN must be exactly 13 digits.")
        return value

    def validate(self, attrs):
        total = attrs.get("total_copies", getattr(self.instance, "total_copies", 1))
        available = attrs.get("available_copies", getattr(self.instance, "available_copies", 1))
        if available > total:
            raise serializers.ValidationError({"available_copies": "Cannot exceed total_copies."})
        return attrs

class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source="user.username")
    book_title = serializers.ReadOnlyField(source="book.title")

    class Meta:
        model = Review
        fields = ["id", "book", "book_title", "user", "rating", "content", "created_at"]
        read_only_fields = ["user", "created_at"]

    def validate_rating(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def validate_content(self, value):
        lower = value.lower()
        if "<" in value or ">" in value or "script" in lower:
            raise serializers.ValidationError("HTML/JS content is not allowed.")
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Review is too short.")
        return value

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)

class LoanSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source="user.username")
    book_title = serializers.ReadOnlyField(source="book.title")

    class Meta:
        model = Loan
        fields = ["id", "book", "book_title", "user", "borrowed_at", "due_at", "returned_at"]
        read_only_fields = ["user", "borrowed_at", "returned_at"]

    def validate(self, attrs):
        book = attrs["book"]
        if book.available_copies < 1:
            raise serializers.ValidationError({"book": "No available copies."})
        if attrs["due_at"] <= dj_tz.now():
            raise serializers.ValidationError({"due_at": "Due date must be in the future."})
        return attrs
