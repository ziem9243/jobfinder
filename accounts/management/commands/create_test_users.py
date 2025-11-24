from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import CandidateProfile
import random
from faker import Faker

# List of US cities with their coordinates
US_CITIES = [
    {"city": "New York", "state": "NY", "lat": 40.7128, "lng": -74.0060},
    {"city": "Los Angeles", "state": "CA", "lat": 34.0522, "lng": -118.2437},
    {"city": "Chicago", "state": "IL", "lat": 41.8781, "lng": -87.6298},
    {"city": "Houston", "state": "TX", "lat": 29.7604, "lng": -95.3698},
    {"city": "Phoenix", "state": "AZ", "lat": 33.4484, "lng": -112.0740},
    {"city": "Philadelphia", "state": "PA", "lat": 39.9526, "lng": -75.1652},
    {"city": "San Antonio", "state": "TX", "lat": 29.4241, "lng": -98.4936},
    {"city": "San Diego", "state": "CA", "lat": 32.7157, "lng": -117.1611},
    {"city": "Dallas", "state": "TX", "lat": 32.7767, "lng": -96.7970},
    {"city": "San Jose", "state": "CA", "lat": 37.3382, "lng": -121.8863},
]

# List of job titles for candidate profiles
JOB_TITLES = [
    "Software Engineer", "Frontend Developer", "Backend Developer", "Full Stack Developer",
    "Data Scientist", "DevOps Engineer", "UX/UI Designer", "Product Manager",
    "QA Engineer", "Mobile Developer", "Data Analyst", "Machine Learning Engineer"
]

class Command(BaseCommand):
    help = 'Create test users with realistic candidate profiles and locations'

    def add_arguments(self, parser):
        parser.add_argument('count', type=int, nargs='?', default=50,
                          help='Number of test candidates to create (default: 50)')

    def handle(self, *args, **options):
        User = get_user_model()
        fake = Faker()
        count = options['count']
        
        # Create recruiter account if it doesn't exist
        recruiter, created = User.objects.get_or_create(
            username='recruiter@example.com',
            defaults={
                'email': 'recruiter@example.com',
                'first_name': 'Recruiter',
                'last_name': 'User',
                'role': User.RECRUITER,
                'is_staff': True
            }
        )
        if created:
            recruiter.set_password('password123')
            recruiter.save()
            self.stdout.write(self.style.SUCCESS(f'Created recruiter account: {recruiter.username} / password123'))
        
        # Create test candidates
        created_count = 0
        for i in range(count):
            # Get a random city
            city_data = random.choice(US_CITIES)
            
            # Generate realistic user data
            first_name = fake.first_name()
            last_name = fake.last_name()
            username = f"{first_name.lower()}.{last_name.lower()}{i}@example.com"
            
            # Create or get user
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': username,
                    'first_name': first_name,
                    'last_name': last_name,
                    'role': User.SEEKER
                }
            )
            
            if created:
                user.set_password('password123')
                user.save()
                
                # Create candidate profile with location data
                job_title = random.choice(JOB_TITLES)
                CandidateProfile.objects.create(
                    user=user,
                    location=f"{city_data['city']}, {city_data['state']}",
                    latitude=city_data['lat'] + (random.random() * 0.5 - 0.25),  # Add some randomness to coordinates
                    longitude=city_data['lng'] + (random.random() * 0.5 - 0.25),
                    headline=f"{job_title} with {random.randint(1, 15)} years of experience",
                    education=f"Bachelor's in {fake.job().split()[0]} from {fake.company()} University",
                    work_experience=f"Previously worked at {fake.company()} as a {fake.job()}",
                    bio=fake.paragraph(nb_sentences=3)
                )
                created_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Successfully created {created_count} test candidates'))
        self.stdout.write(self.style.SUCCESS('Recruiter login: recruiter@example.com / password123'))
        self.stdout.write(self.style.SUCCESS('Candidate logins: firstname.lastnameX@example.com / password123'))
