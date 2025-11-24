from math import radians, sin, cos, sqrt, atan2
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from accounts.forms import ProfileForm
from .models import JobPost, Skill, Application, Profile
from django.contrib.auth.decorators import login_required

from django.http import JsonResponse
import json
from django.core.serializers import serialize
from django.urls import reverse

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

def haversine_distance_miles(lat1, lon1, lat2, lon2):
    """Calculates distance in miles by converting haversine (KM) result."""
    KILOMETERS_TO_MILES = 0.621371
    return haversine(lat1, lon1, lat2, lon2) * KILOMETERS_TO_MILES

def index(request):
    # --- your existing filtering logic here ---
    # If you have search/filter code, LEAVE IT.
    # The only requirement is that by here `jobs` is a queryset of JobPost.
    jobs = JobPost.objects.all()  # or your filtered queryset

    # Which tab is selected: list or map
    view_mode = request.GET.get("view", "list")

    # --- build JSON-friendly list for the map ---
    jobs_for_map = []
    for job in jobs:
        jobs_for_map.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "location": job.location,
            "latitude": job.latitude,
            "longitude": job.longitude,
            "min_salary": job.min_salary,
            "max_salary": job.max_salary,
            "remote": job.remote,
            "visa_sponsorship": job.visa_sponsorship,
            # distance may be annotated elsewhere; use getattr so it doesn't crash
            "distance_km": getattr(job, "distance_km", None),
            "distance_miles": getattr(job, "distance_miles", None),
            # flatten skills to a simple list of names
            "skills": [s.name for s in job.skills.all()],
            # link used in popup if needed
            "apply_url": reverse("home:apply_job", args=[job.id]),
        })

    # --- build template context ---
    context = {
        # ALWAYS pass the queryset for the list UI
        "jobs": jobs,

        # Map gets its own JSON list
        "jobs_for_map": jobs_for_map,

        "view_mode": view_mode,

        # keep whatever else was already here:
        # "all_skills": all_skills,
        # "selected_skills": selected_skills,
        # "user_lat": user_lat,
        # "user_lon": user_lon,
        # "distance": distance,
        # etc.
    }

    return render(request, "home/index.html", context)

def apply_job(request, job_id):
    job = get_object_or_404(JobPost, id=job_id)

    if request.method == "POST":
        note = request.POST.get("note", "")
        applicant = request.user if request.user.is_authenticated else None
        Application.objects.create(
            job=job,
            applicant=applicant,
            note=note
        )
        messages.success(request, f"Applied to {job.title} successfully!")
        return redirect("home:index")

    return redirect("home:index")


@login_required
def profile_view(request):
    profile, created = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("home:profile")
    else:
        form = ProfileForm(instance=profile)
    return render(request, "home/profile.html", {"form": form})


@login_required
def my_applications(request):
    """Display all applications for the current user with their status"""
    applications = Application.objects.filter(applicant=request.user).order_by('-applied_at')
    
    # Group applications by status for better organization
    status_groups = {
        'applied': applications.filter(status=Application.APPLIED),
        'review': applications.filter(status=Application.REVIEW),
        'interview': applications.filter(status=Application.INTERVIEW),
        'offer': applications.filter(status=Application.OFFER),
        'closed': applications.filter(status=Application.CLOSED),
    }
    
    return render(request, "home/my_applications.html", {
        "applications": applications,
        "status_groups": status_groups,
    })


@login_required
def job_recommendations(request):
    """Display job recommendations based on user's skills"""
    try:
        # Get user's profile and skills
        profile = Profile.objects.get(user=request.user)
        user_skills = set(profile.skills.all())
        
        if not user_skills:
            # If user has no skills, show all jobs
            recommended_jobs = JobPost.objects.filter(approved=True).order_by('-created_at')
            job_context = {}
        else:
            # Get all approved jobs
            all_jobs = JobPost.objects.filter(approved=True)
            
            # Calculate match scores for each job
            job_scores = []
            for job in all_jobs:
                job_skills = set(job.skills.all())
                
                if not job_skills:
                    # If job has no skills specified, give it a low score
                    match_score = 0.1
                    match_reason = "Job has no specific skills listed"
                else:
                    # Calculate skill match percentage
                    common_skills = user_skills.intersection(job_skills)
                    match_percentage = len(common_skills) / len(job_skills)
                    
                    # Bonus for having more matching skills
                    skill_bonus = len(common_skills) * 0.1
                    
                    # Calculate final score
                    match_score = match_percentage + skill_bonus
                    
                    if match_percentage == 1.0:
                        match_reason = f"Perfect match! You have all required skills: {', '.join([s.name for s in common_skills])}"
                    elif match_percentage >= 0.5:
                        match_reason = f"Good match! You have {len(common_skills)}/{len(job_skills)} skills: {', '.join([s.name for s in common_skills])}"
                    else:
                        match_reason = f"Partial match. You have {len(common_skills)}/{len(job_skills)} skills: {', '.join([s.name for s in common_skills])}"
                
                # Add job with score and reason
                job_scores.append({
                    'job': job,
                    'score': match_score,
                    'match_reason': match_reason,
                    'common_skills': list(common_skills) if 'common_skills' in locals() else [],
                    'missing_skills': list(job_skills - user_skills) if 'job_skills' in locals() and job_skills else []
                })
            
            # Sort by match score (highest first)
            job_scores.sort(key=lambda x: x['score'], reverse=True)
            
            # Get the recommended jobs
            recommended_jobs = [item['job'] for item in job_scores]
            
            # Pass additional context for the template
            job_context = {item['job'].id: {
                'score': item['score'],
                'match_reason': item['match_reason'],
                'common_skills': item['common_skills'],
                'missing_skills': item['missing_skills']
            } for item in job_scores}
    
    except Profile.DoesNotExist:
        # If user has no profile, show all jobs
        recommended_jobs = JobPost.objects.filter(approved=True).order_by('-created_at')
        job_context = {}
        user_skills = set()
    
    # Get user's applied job IDs to exclude them from recommendations
    applied_job_ids = Application.objects.filter(applicant=request.user).values_list('job_id', flat=True)
    
    # Filter out already applied jobs
    recommended_jobs = [job for job in recommended_jobs if job.id not in applied_job_ids]
    
    # Apply commute radius filtering if user has location and commute radius
    try:
        profile = Profile.objects.get(user=request.user)
        user_commute_radius = profile.commute_radius_miles
        
        if user_commute_radius and user_commute_radius > 0:
            # Get user's location from profile
            user_lat = profile.latitude
            user_lon = profile.longitude
            
            # Only apply distance filtering if user has set their location
            if user_lat and user_lon:
                # Calculate distances and filter
                filtered_jobs = []
                for job in recommended_jobs:
                    if job.remote:
                        # Always include remote jobs
                        filtered_jobs.append(job)
                    elif job.latitude and job.longitude:
                        # Calculate distance for non-remote jobs
                        distance_km = haversine(user_lat, user_lon, job.latitude, job.longitude)
                        distance_miles = distance_km * 0.621371
                        
                        if distance_miles <= user_commute_radius:
                            job.distance_miles = round(distance_miles, 2)
                            filtered_jobs.append(job)
                    else:
                        # Include jobs without coordinates (fallback)
                        filtered_jobs.append(job)
                
                recommended_jobs = filtered_jobs
    except Profile.DoesNotExist:
        pass
    
    return render(request, "home/job_recommendations.html", {
        "recommended_jobs": recommended_jobs,
        "job_context": job_context,
        "user_skills": user_skills,
        "applied_job_ids": applied_job_ids,
    })

    