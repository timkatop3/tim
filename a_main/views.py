from django.shortcuts import render
from a_user.models import CustomUser
from a_tests.models import Test, TestAttempt
from a_polls.models import Poll
from django.db import models

def error_404(request):
    return render(request, 'errors/404.html', status=404)
def error_500(request):
    return render(request, 'errors/500.html', status=500)
def error_403(request):
    return render(request, 'errors/403.html', status=403)
def error_502(request):
    return render(request, 'errors/502.html', status=502)
def error_503(request):
    return render(request, 'errors/503.html', status=503)

def home(request):
    total_users = CustomUser.objects.count()
    total_completions = TestAttempt.objects.count()
    total_tests = Test.objects.count()
    context={
        'total_users': total_users,
        'total_completions': total_completions,
        'total_tests': total_tests,
        'popular_tests': Test.objects.annotate(attempts_count=models.Count('attempts')).order_by('-attempts_count')[:5],
    }
    return render(request, 'a_main/index.html', context)