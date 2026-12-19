from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Category, Event, User


class Command(BaseCommand):
    help = 'Seed the database with sample EventHub users, categories, and events.'

    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(
            email='admin@eventhub.io',
            defaults={
                'first_name': 'EventHub',
                'last_name': 'Admin',
                'role': User.Role.ORGANIZER,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin.set_password('EventHubAdmin123!')
            admin.save()

        organizer, created = User.objects.get_or_create(
            email='organizer@eventhub.io',
            defaults={
                'first_name': 'Lwin',
                'last_name': 'Min',
                'role': User.Role.ORGANIZER,
            },
        )
        if created:
            organizer.set_password('Organizer123!')
            organizer.save()

        alice, created = User.objects.get_or_create(
            email='alice@eventhub.io',
            defaults={
                'first_name': 'Alice',
                'last_name': 'Tan',
                'role': User.Role.ATTENDEE,
            },
        )
        if created:
            alice.set_password('Attendee123!')
            alice.save()

        bob, created = User.objects.get_or_create(
            email='bob@eventhub.io',
            defaults={
                'first_name': 'Bob',
                'last_name': 'Kyaw',
                'role': User.Role.ATTENDEE,
            },
        )
        if created:
            bob.set_password('Attendee123!')
            bob.save()

        webdev, _ = Category.objects.get_or_create(
            slug='webdev',
            defaults={
                'name': 'Web Development',
                'description': 'Backend, frontend, and full-stack web conferences.',
            },
        )
        cloud, _ = Category.objects.get_or_create(
            slug='cloud-devops',
            defaults={
                'name': 'Cloud & DevOps',
                'description': 'Cloud networking, containers, and deployment sessions.',
            },
        )
        ai_data, _ = Category.objects.get_or_create(
            slug='ai-data',
            defaults={
                'name': 'AI & Data',
                'description': 'Machine learning, analytics, and data engineering.',
            },
        )

        now = timezone.now()
        events_data = [
            {
                'title': 'Django & Modern Web Summit',
                'description': 'Building fast RESTful APIs with Django 5.x and DRF.',
                'category': webdev,
                'organizer': organizer,
                'price': Decimal('99.00'),
                'max_capacity': 100,
                'registered_attendees': 85,
                'location': 'Yangon Convention Center',
                'start_date': now + timedelta(days=14),
                'is_active': True,
                'attendees': [alice, bob],
            },
            {
                'title': 'Intro to Cloud Networking',
                'description': 'Hands-on VPC, DNS, and load balancing webinar.',
                'category': cloud,
                'organizer': organizer,
                'price': Decimal('25.00'),
                'max_capacity': 50,
                'registered_attendees': 62,
                'location': 'Online',
                'start_date': now + timedelta(days=21),
                'is_active': True,
                'attendees': [alice],
            },
            {
                'title': 'Enterprise AI Architecture',
                'description': 'Scaling ML pipelines and LLM inference in production.',
                'category': ai_data,
                'organizer': organizer,
                'price': Decimal('199.00'),
                'max_capacity': 80,
                'registered_attendees': 95,
                'location': 'Yangon Tech Hub',
                'start_date': now + timedelta(days=30),
                'is_active': True,
                'attendees': [bob],
            },
            {
                'title': 'Legacy Systems Workshop',
                'description': 'Archived workshop on maintaining legacy monoliths.',
                'category': ai_data,
                'organizer': organizer,
                'price': Decimal('15.00'),
                'max_capacity': 40,
                'registered_attendees': 10,
                'location': 'Online',
                'start_date': now + timedelta(days=45),
                'is_active': False,
                'attendees': [],
            },
        ]

        for item in events_data:
            attendees = item.pop('attendees')
            event, _ = Event.objects.update_or_create(
                title=item['title'],
                defaults=item,
            )
            event.attendees.set(attendees)

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {User.objects.count()} users, '
                f'{Category.objects.count()} categories, '
                f'and {Event.objects.count()} events.'
            )
        )
