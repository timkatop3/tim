# a_user/pipeline.py
import requests
from urllib.parse import urlunparse, urlencode
from django.utils import timezone
from social_core.exceptions import AuthForbidden
from django.contrib.auth import get_user_model
from .models import TravelUserProfile

def save_user_profile(backend, user, response, *args, **kwargs):
    """Сохраняет расширенные данные из Google People API в профиль пользователя"""
    User = get_user_model()
    
    # Пропускаем, если пользователь не той модели или не Google
    if not isinstance(user, User) or backend.name != 'google-oauth2':
        return

    # Проверяем, есть ли токен для People API
    if 'access_token' not in response:
        return

    # Запрашиваем дополнительные данные
    api_url = urlunparse((
        'https',
        'people.googleapis.com',
        '/v1/people/me',
        None,
        urlencode({
            'personFields': 'genders,birthdays,biographies,photos',
            'access_token': response['access_token']
        }),
        None
    ))

    try:
        resp = requests.get(api_url, timeout=5)
        if resp.status_code != 200:
            print(f"Google People API error: {resp.status_code}")
            return
        data = resp.json()
    except Exception as e:
        print(f"Request error: {e}")
        return

    # Получаем или создаём профиль
    user_profile, _ = TravelUserProfile.objects.get_or_create(user=user)

    # 🔹 Пол
    if 'genders' in data and data['genders']:
        value = data['genders'][0].get('value', '').lower()
        if value in ['male', 'female', 'other']:
            user_profile.gender = value

    # 🔹 Биография
    if 'biographies' in data and data['biographies']:
        bio = data['biographies'][0].get('value', '')
        user_profile.aboutMe = bio[:512]  # Обрезаем до 512 символов

    # 🔹 Возраст (только год рождения)
    if 'birthdays' in data and data['birthdays']:
        bdate = data['birthdays'][0].get('date', {})
        year = bdate.get('year')
        if year:
            age = timezone.now().year - year
            if 18 <= age <= 120:  # Валидный диапазон
                user_profile.age = age
            elif age < 18:
                # ⚠️ Опционально: блокировка несовершеннолетних
                # user.delete()
                # raise AuthForbidden(backend)
                pass

    # 🔹 Аватар
    if 'photos' in data and data['photos']:
        user_profile.avatar_url = data['photos'][0].get('url', '')

    user_profile.save()