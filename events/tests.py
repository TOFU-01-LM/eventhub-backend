from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Event, User


class EventHubAPITests(APITestCase):
    def setUp(self):
        self.organizer = User.objects.create_user(
            email='org@eventhub.io',
            password='StrongPassword123!',
            first_name='Lwin',
            last_name='Min',
            role=User.Role.ORGANIZER,
        )
        self.attendee1 = User.objects.create_user(
            email='a1@eventhub.io',
            password='StrongPassword123!',
            first_name='Alice',
            role=User.Role.ATTENDEE,
        )
        self.attendee2 = User.objects.create_user(
            email='a2@eventhub.io',
            password='StrongPassword123!',
            first_name='Bob',
            role=User.Role.ATTENDEE,
        )

        self.webdev = Category.objects.create(name='Web Development', slug='webdev')
        self.cloud = Category.objects.create(name='Cloud & DevOps', slug='cloud-devops')
        self.ai_data = Category.objects.create(name='AI & Data', slug='ai-data')

        now = timezone.now()
        self.event_webdev = Event.objects.create(
            title='Django Summit',
            description='Deep dive into Django 5.x',
            category=self.webdev,
            organizer=self.organizer,
            price=Decimal('99.00'),
            max_capacity=100,
            registered_attendees=80,
            location='Yangon',
            start_date=now + timedelta(days=5),
            is_active=True,
        )
        self.event_webdev.attendees.set([self.attendee1, self.attendee2])

        self.event_budget_overbooked = Event.objects.create(
            title='Cloud Basics',
            description='Affordable networking intro',
            category=self.cloud,
            organizer=self.organizer,
            price=Decimal('25.00'),
            max_capacity=50,
            registered_attendees=62,
            location='Online',
            start_date=now + timedelta(days=10),
            is_active=True,
        )
        self.event_budget_overbooked.attendees.set([self.attendee1])

        self.event_expensive = Event.objects.create(
            title='AI Architecture',
            description='Production AI systems',
            category=self.ai_data,
            organizer=self.organizer,
            price=Decimal('199.00'),
            max_capacity=40,
            registered_attendees=55,
            location='Yangon Tech Hub',
            start_date=now + timedelta(days=15),
            is_active=True,
        )
        self.event_expensive.attendees.set([self.attendee2])

        self.event_inactive = Event.objects.create(
            title='Archived Webinar',
            description='Inactive legacy session',
            category=self.ai_data,
            organizer=self.organizer,
            price=Decimal('10.00'),
            max_capacity=30,
            registered_attendees=40,
            location='Online',
            start_date=now + timedelta(days=20),
            is_active=False,
        )

    def test_email_user_authentication_and_login(self):
        self.assertEqual(User.USERNAME_FIELD, 'email')
        self.assertIsNone(User.username)

        ok_res = self.client.post(
            '/api/auth/login/',
            {'email': 'org@eventhub.io', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(ok_res.status_code, status.HTTP_200_OK)
        self.assertIn('token', ok_res.data)
        self.assertEqual(ok_res.data['user']['email'], 'org@eventhub.io')

        bad_res = self.client.post(
            '/api/auth/login/',
            {'email': 'org@eventhub.io', 'password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(bad_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_n_plus_one_query_optimization(self):
        now = timezone.now()
        for i in range(5):
            extra = Event.objects.create(
                title=f'Extra Conference {i}',
                category=self.webdev,
                organizer=self.organizer,
                price=Decimal('45.00'),
                max_capacity=60,
                registered_attendees=20,
                start_date=now + timedelta(days=30 + i),
                is_active=True,
            )
            extra.attendees.set([self.attendee1, self.attendee2])

        # Expect exactly 2 SQL queries regardless of number of events:
        # 1) Events JOIN category JOIN organizer
        # 2) Prefetched attendees M2M
        with self.assertNumQueries(2):
            res = self.client.get('/api/events/')
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertEqual(len(res.data), 8)

    def test_q_object_budget_or_webdev(self):
        res = self.client.get('/api/events/budget-or-webdev/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = {item['title'] for item in res.data}
        self.assertEqual(titles, {'Django Summit', 'Cloud Basics'})

    def test_f_expression_overbooked(self):
        res = self.client.get('/api/events/overbooked/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = {item['title'] for item in res.data}
        self.assertEqual(titles, {'Cloud Basics', 'AI Architecture'})

    def test_crud_and_http_status_codes(self):
        # 201 Created
        payload = {
            'title': 'DRF Mastery Workshop',
            'description': 'Hands-on serializer and viewset training',
            'category_id': self.webdev.id,
            'organizer_id': self.organizer.id,
            'attendee_ids': [self.attendee1.id],
            'price': '40.00',
            'max_capacity': 30,
            'registered_attendees': 12,
            'location': 'Online',
            'start_date': (timezone.now() + timedelta(days=7)).isoformat(),
            'is_active': True,
        }
        create_res = self.client.post('/api/events/', payload, format='json')
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        event_id = create_res.data['id']

        # 200 OK (Retrieve)
        get_res = self.client.get(f'/api/events/{event_id}/')
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data['title'], 'DRF Mastery Workshop')

        # 200 OK (Partial Update)
        patch_res = self.client.patch(
            f'/api/events/{event_id}/',
            {'registered_attendees': 35},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertTrue(patch_res.data['is_overbooked'])

        # 204 No Content (Delete)
        del_res = self.client.delete(f'/api/events/{event_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

        # 400 Bad Request (Validation failure)
        invalid_res = self.client.post(
            '/api/events/',
            {**payload, 'price': '-10.00', 'max_capacity': 0},
            format='json',
        )
        self.assertEqual(invalid_res.status_code, status.HTTP_400_BAD_REQUEST)

        # 404 Not Found
        missing_res = self.client.get('/api/events/99999/')
        self.assertEqual(missing_res.status_code, status.HTTP_404_NOT_FOUND)
