from rest_framework import serializers
from a_tests.models import Test, Question, TestAttempt
from a_user.models import CustomUser

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'date_joined']

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ['id', 'text', 'order']

class TestSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)
    owner = UserSerializer(read_only=True)
    
    class Meta:
        model = Test
        fields = ['id', 'title', 'description', 'test_type', 'is_one_time', 'owner', 'questions', 'created_at']

class TestAttemptSerializer(serializers.ModelSerializer):
    test = TestSerializer(read_only=True)
    class Meta:
        model = TestAttempt
        fields = ['id', 'test', 'score', 'completed_at']