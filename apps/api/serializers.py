from rest_framework import serializers
from apps.ideas.models import Idea, IdeaCategory
from apps.accounts.models import User
from apps.projects.models import Project, Task
from apps.events.models import Event


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'avatar', 'job_title',
                  'department', 'points', 'level']
        read_only_fields = ['points', 'level']


class IdeaCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = IdeaCategory
        fields = '__all__'


class IdeaSerializer(serializers.ModelSerializer):
    submitter = UserSerializer(read_only=True)
    category = IdeaCategorySerializer(read_only=True)
    vote_score = serializers.ReadOnlyField()

    class Meta:
        model = Idea
        fields = '__all__'
        read_only_fields = ['ai_score', 'ai_feedback', 'created_at', 'updated_at']


class ProjectSerializer(serializers.ModelSerializer):
    project_manager = UserSerializer(read_only=True)
    team_members = UserSerializer(many=True, read_only=True)

    class Meta:
        model = Project
        fields = '__all__'


class TaskSerializer(serializers.ModelSerializer):
    assigned_to = UserSerializer(many=True, read_only=True)

    class Meta:
        model = Task
        fields = '__all__'


class EventSerializer(serializers.ModelSerializer):
    organizer = UserSerializer(read_only=True)
    participant_count = serializers.ReadOnlyField()
    is_upcoming = serializers.ReadOnlyField()

    class Meta:
        model = Event
        fields = '__all__'