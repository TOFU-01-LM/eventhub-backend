from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import F, Q
from django.utils.text import slugify


class CustomUserManager(BaseUserManager):
    """Manager for email-based User model without a username field."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set.')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', User.Role.ORGANIZER)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom EventHub user model authenticating via email address."""

    class Role(models.TextChoices):
        ORGANIZER = 'organizer', 'Organizer'
        ATTENDEE = 'attendee', 'Attendee'

    username = None
    email = models.EmailField('email address', unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.ATTENDEE,
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def __str__(self):
        return self.email


class Category(models.Model):
    """Category for organizing tech conferences and webinars."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    """Custom QuerySet with N+1 optimization and complex ORM lookups."""

    def active_with_relations(self):
        """Fetch active events with category, organizer, and attendees optimized."""
        return (
            self.filter(is_active=True)
            .select_related('category', 'organizer')
            .prefetch_related('attendees')
        )

    def budget_or_webdev(self):
        """Retrieve events where price < $50.00 OR category slug is 'webdev'."""
        return self.filter(Q(price__lt=Decimal('50.00')) | Q(category__slug='webdev'))

    def overbooked(self):
        """Filter events where registered_attendees exceeds max_capacity."""
        return self.filter(registered_attendees__gt=F('max_capacity'))


class EventManager(models.Manager):
    """Custom manager exposing optimized EventQuerySet methods."""

    def get_queryset(self):
        return EventQuerySet(self.model, using=self._db)

    def active_with_relations(self):
        return self.get_queryset().active_with_relations()

    def budget_or_webdev(self):
        return self.get_queryset().budget_or_webdev()

    def overbooked(self):
        return self.get_queryset().overbooked()


class Event(models.Model):
    """Conference or webinar event managed on EventHub."""

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='events',
    )
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organized_events',
    )
    attendees = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='attended_events',
        blank=True,
    )
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    max_capacity = models.PositiveIntegerField()
    registered_attendees = models.PositiveIntegerField(default=0)
    location = models.CharField(max_length=200, default='Online')
    start_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EventManager()

    class Meta:
        ordering = ['start_date', 'id']

    def __str__(self):
        return self.title
