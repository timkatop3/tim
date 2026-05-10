from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .forms import EmailRegistrationForm, EmailAuthenticationForm
from a_tests.models import Test, TestAttempt
from a_polls.models import Poll, PollResponse
from .models import TravelUserProfile
from django.shortcuts import get_object_or_404, render, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.db import transaction

def register_view(request):
    next_url = request.GET.get('next', request.POST.get('next', '/'))
    if request.user.is_authenticated:
        return redirect(next_url)

    if request.method == 'POST':
        form = EmailRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='a_user.backends.EmailAuthBackend')
            messages.success(request, 'Регистрация успешна!')
            return redirect(next_url)
    else:
        form = EmailRegistrationForm()
    
    return render(request, 'auth/register.html', {'form': form, 'next': next_url})


def login_view(request):
    next_url = request.GET.get('next', request.POST.get('next', '/'))
    print(f"DEBUG NEXT URL: '{next_url}'")
    if request.user.is_authenticated:
        return redirect(next_url)
    
    if request.method == 'POST':
        form = EmailAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user, backend='a_user.backends.EmailAuthBackend')
            messages.success(request, f'Добро пожаловать, {user.email}!')
            return redirect(next_url)
    else:
        form = EmailAuthenticationForm()
    
    return render(request, 'auth/login.html', {'form': form, 'next': next_url})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта')
    return redirect('login')

def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    
    user = request.user
    
    try:
        profile = user.traveluserprofile
    except TravelUserProfile.DoesNotExist:
        profile = None

    created_tests = Test.objects.filter(owner=user).order_by('-created_at')[:9]
    created_polls = Poll.objects.filter(owner=user).order_by('-created_at')[:9]
    
    completed_tests = TestAttempt.objects.filter(
        user=user, completed_at__isnull=False
    ).select_related('test', 'final_result').order_by('-completed_at')[:9]
    
    completed_polls = PollResponse.objects.filter(
        user=user, completed_at__isnull=False
    ).select_related('poll').order_by('-completed_at')[:9]

    stats = {
        'created_tests': Test.objects.filter(owner=user).count(),
        'completed_tests': TestAttempt.objects.filter(user=user, completed_at__isnull=False).count(),
        'created_polls': Poll.objects.filter(owner=user).count(),
        'completed_polls': PollResponse.objects.filter(user=user, completed_at__isnull=False).count(),
    }

    return render(request, 'a_user/profile.html', {
        'user': user,
        'profile': profile,
        'created_tests': created_tests,
        'created_polls': created_polls,
        'completed_tests': completed_tests,
        'completed_polls': completed_polls,
        'stats': stats,
    })


