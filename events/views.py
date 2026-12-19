from decimal import Decimal, InvalidOperation

from django.contrib.auth import authenticate
from django.db.models import Q
from rest_framework import generics, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Event, User
from .serializers import (
    CategorySerializer,
    EmailLoginSerializer,
    EventSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)


class EmailLoginView(APIView):
    """Authenticate a user with email and password and return an auth token."""

    def post(self, request):
        serializer = EmailLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request,
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            return Response(
                {'detail': 'Invalid email or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'token': token.key,
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class UserListCreateView(generics.ListCreateAPIView):
    """List users or register a new email-based user."""

    queryset = User.objects.all().order_by('id')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserRegistrationSerializer
        return UserSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for event categories."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class EventViewSet(viewsets.ModelViewSet):
    """CRUD and optimized query endpoints for conference events."""

    serializer_class = EventSerializer

    def get_queryset(self):
        include_inactive = (
            self.request.query_params.get('include_inactive', '').lower() == 'true'
        )
        if self.action == 'list' and not include_inactive:
            queryset = Event.objects.active_with_relations()
        else:
            queryset = Event.objects.select_related('category', 'organizer').prefetch_related(
                'attendees'
            )

        if self.action == 'list':
            category_slug = self.request.query_params.get('category')
            if category_slug:
                queryset = queryset.filter(category__slug=category_slug)

            max_price_param = self.request.query_params.get('max_price')
            if max_price_param is not None:
                try:
                    max_price = Decimal(max_price_param)
                except InvalidOperation as exc:
                    raise ValidationError({'max_price': 'Enter a valid number.'}) from exc
                queryset = queryset.filter(price__lte=max_price)

            search = self.request.query_params.get('search')
            if search:
                queryset = queryset.filter(
                    Q(title__icontains=search)
                    | Q(description__icontains=search)
                    | Q(location__icontains=search)
                )

            if self.request.query_params.get('overbooked', '').lower() == 'true':
                queryset = queryset.overbooked()

        return queryset

    @action(detail=False, methods=['get'], url_path='budget-or-webdev')
    def budget_or_webdev(self, request):
        """Return active events with price < $50.00 OR category slug 'webdev' (Q lookup)."""
        events = Event.objects.active_with_relations().budget_or_webdev()
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='overbooked')
    def overbooked(self, request):
        """Return active events where registered_attendees > max_capacity (F expression)."""
        events = Event.objects.active_with_relations().overbooked()
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)
