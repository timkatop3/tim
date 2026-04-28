from django.db import models
from django.conf import settings

# accounts/models.py
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

class CustomUserManager(BaseUserManager):
    """Менеджер, использующий email как обязательное поле"""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email обязателен')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """Пользователь с email вместо username"""
    
    username = None  # ❌ Убираем username
    email = models.EmailField('email address', unique=True, db_index=True)
    
    USERNAME_FIELD = 'email'  # ✅ Поле для аутентификации
    REQUIRED_FIELDS = []      # Поля, требуемые при создании суперпользователя
    
    objects = CustomUserManager()
    
    def __str__(self):
        return self.email
    
class TravelUserProfile(models.Model):
    GENDER_CHOICES = [
        ('male', 'Мужской'),
        ('female', 'Женский'),
        ('other', 'Другой'),
        ('prefer_not_to_say', 'Предпочитаю не указывать'),
    ]
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,  # ✅ Ссылка на вашу кастомную модель
        on_delete=models.CASCADE,
        related_name='traveluserprofile'  # 🔹 Важно: это имя используется в pipeline.py
    )
    
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True, default='')
    aboutMe = models.TextField(max_length=512, blank=True, default='')
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    avatar_url = models.URLField(blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Профиль путешественника'
        verbose_name_plural = 'Профили путешественников'
    
    def __str__(self):
        return f'Профиль: {self.user.email}'