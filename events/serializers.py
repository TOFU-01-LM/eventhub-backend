from decimal import Decimal

from rest_framework import serializers

from .models import Category, Event, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'email', 'password', 'first_name', 'last_name', 'role']
        read_only_fields = ['id']

    def create(self, validated_data):
        password = validated_data.pop('password')
        return User.objects.create_user(password=password, **validated_data)


class EmailLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class CategorySerializer(serializers.ModelSerializer):
    slug = serializers.SlugField(required=False, allow_blank=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description']
        read_only_fields = ['id']


class EventSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    organizer = UserSerializer(read_only=True)
    attendees = UserSerializer(many=True, read_only=True)

    category_id = serializers.PrimaryKeyRelatedField(
        source='category',
        queryset=Category.objects.all(),
        write_only=True,
    )
    organizer_id = serializers.PrimaryKeyRelatedField(
        source='organizer',
        queryset=User.objects.all(),
        write_only=True,
    )
    attendee_ids = serializers.PrimaryKeyRelatedField(
        source='attendees',
        queryset=User.objects.all(),
        many=True,
        write_only=True,
        required=False,
    )
    is_overbooked = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'description',
            'category',
            'category_id',
            'organizer',
            'organizer_id',
            'attendees',
            'attendee_ids',
            'price',
            'max_capacity',
            'registered_attendees',
            'is_overbooked',
            'location',
            'start_date',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_is_overbooked(self, obj):
        return obj.registered_attendees > obj.max_capacity

    def validate_price(self, value):
        if value < Decimal('0.00'):
            raise serializers.ValidationError('Price cannot be negative.')
        return value

    def validate_max_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError('Max capacity must be at least 1.')
        return value
