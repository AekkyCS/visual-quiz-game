from django.contrib import admin
from .models import Category, Question, Choice, GameSession, SessionAnswer


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['id', 'text', 'category', 'difficulty', 'is_active']
    list_filter = ['category', 'difficulty', 'is_active']
    search_fields = ['text']
    inlines = [ChoiceInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'icon', 'slug']


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'score', 'category', 'is_complete', 'started_at']
    list_filter = ['is_complete', 'category']


admin.site.register(SessionAnswer)
