from django.conf import settings
from django.db import models
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from geopy.geocoders import Nominatim



class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    headline = models.CharField(max_length=255, blank=True)
    skills = models.ManyToManyField("Skill", blank=True)
    education = models.TextField(blank=True)
    work_experience = models.TextField(blank=True)
    links = models.TextField(blank=True)  # e.g. LinkedIn, GitHub, Portfolio
    location = models.CharField(max_length=200, blank=True)
    latitude = models.FloatField(null=True, blank=True, help_text="User's latitude for location-based job matching")
    longitude = models.FloatField(null=True, blank=True, help_text="User's longitude for location-based job matching")
    
    # Commute preferences
    commute_radius_miles = models.PositiveIntegerField(
        default=0, 
        help_text="Preferred commute radius in miles (0 = no limit)"
    )

    # Privacy settings
    show_headline = models.BooleanField(default=True, help_text="Show headline to recruiters")
    show_skills = models.BooleanField(default=True, help_text="Show skills to recruiters")
    show_education = models.BooleanField(default=True, help_text="Show education to recruiters")
    show_work_experience = models.BooleanField(default=True, help_text="Show work experience to recruiters")
    show_links = models.BooleanField(default=True, help_text="Show links to recruiters")
    show_location = models.BooleanField(default=True, help_text="Show location to recruiters")
    profile_visible = models.BooleanField(default=True, help_text="Make profile visible to recruiters in search")

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"
class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class JobPost(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    skills = models.ManyToManyField(Skill, blank=True, related_name="jobs")
    location = models.CharField(max_length=200, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    min_salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    remote = models.BooleanField(default=False)
    visa_sponsorship = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_posts",
    )
    class Meta:
        verbose_name = "Job Post"
        verbose_name_plural = "Job Posts"
        ordering = ['-created_at']

    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=True)
    def save(self, *args, **kwargs):
        """
        Overrides the save method to perform geocoding before saving if 
        the location field has been set or changed.
        """
        # Check if the instance is being created or if the location has changed
        if not self.pk or self._is_location_changed():
            self._geocode_location()

        super().save(*args, **kwargs)

    def _is_location_changed(self):
        """Helper to check if the location field has changed."""
        try:
            # Fetch the old instance from the database
            old_instance = JobPost.objects.get(pk=self.pk)
            # Only geocode if the location string is different
            return old_instance.location != self.location
        except JobPost.DoesNotExist:
            return True # New instance

    def _geocode_location(self):
        """Use Nominatim to convert the address into coordinates."""
        if not self.location:
            self.latitude = None
            self.longitude = None
            return

        try:
            # Geopy requires a unique user_agent string
            geolocator = Nominatim(user_agent="job-board-app-geocoder")
            # Set a timeout for the external API call
            location_obj = geolocator.geocode(self.location, timeout=10)
            
            if location_obj:
                self.latitude = location_obj.latitude
                self.longitude = location_obj.longitude
            else:
                self.latitude = None
                self.longitude = None
                print(f"Warning: Could not geocode address: {self.location}")

        except (GeocoderTimedOut, GeocoderServiceError) as e:
            print(f"Error during geocoding for '{self.location}': {e}")
            self.latitude = None
            self.longitude = None

    def __str__(self):
        return self.title

class PipelineStage(models.Model):
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)
    
    def __str__(self):
        return self.name

class Application(models.Model):
    APPLIED = "applied"
    REVIEW = "review"
    INTERVIEW = "interview"
    OFFER = "offer"
    CLOSED = "closed"
    
    STATUS_CHOICES = [
        (APPLIED, "Applied"),
        (REVIEW, "Under Review"),
        (INTERVIEW, "Interview"),
        (OFFER, "Offer"),
        (CLOSED, "Closed"),
    ]
    
    job = models.ForeignKey(JobPost, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    note = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=APPLIED)
    status_updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        who = self.applicant.username if self.applicant else "Anonymous"
        return f"{who} -> {self.job.title} ({self.get_status_display()})"
