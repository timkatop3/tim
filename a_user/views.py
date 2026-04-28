# accounts/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from .forms import EmailRegistrationForm, EmailAuthenticationForm

def register_view(request):
    if request.user.is_authenticated:
        return redirect('/')
    
    if request.method == 'POST':
        form = EmailRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='a_user.backends.EmailAuthBackend')
            messages.success(request, 'Регистрация успешна!')
            return redirect('/')
    else:
        form = EmailRegistrationForm()
    
    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('/')
    
    if request.method == 'POST':
        form = EmailAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user, backend='a_user.backends.EmailAuthBackend')
            messages.success(request, f'Добро пожаловать, {user.email}!')
            return redirect('/')
    else:
        form = EmailAuthenticationForm()
    
    return render(request, 'auth/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта')
    return redirect('login')

def profile_view(request):
    if not request.user.is_authenticated:
        return redirect('login')
    
    return render(request, 'a_user/profile.html', {'user': request.user})