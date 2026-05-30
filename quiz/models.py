import uuid
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    icon = models.CharField(max_length=10, default='📚')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Question(models.Model):
    DIFFICULTY_CHOICES = [
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard'),
    ]
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='Medium')
    explanation = models.TextField(blank=True)
    time_limit = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.text[:80]

    def correct_choice(self):
        return self.choices.filter(is_correct=True).first()


class Choice(models.Model):
    LABEL_CHOICES = [('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')]
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    label = models.CharField(max_length=1, choices=LABEL_CHOICES)
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ['label']

    def __str__(self):
        return f'{self.label}: {self.text[:50]}'


class GameSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    player_name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL)
    total_questions = models.IntegerField(default=10)
    score = models.IntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_complete = models.BooleanField(default=False)

    class Meta:
        ordering = ['-score', 'completed_at']

    def __str__(self):
        return f'{self.player_name} — {self.score}'

    def correct_count(self):
        return self.answers.filter(is_correct=True).count()

    def avg_time_seconds(self):
        answers = self.answers.exclude(time_taken_ms=0)
        if not answers.exists():
            return 0
        total = sum(a.time_taken_ms for a in answers)
        return round(total / answers.count() / 1000, 1)

    def grade(self):
        pct = (self.score / (self.total_questions * 10)) * 100 if self.total_questions else 0
        if pct >= 95: return 'A+'
        if pct >= 90: return 'A'
        if pct >= 85: return 'A-'
        if pct >= 80: return 'B+'
        if pct >= 75: return 'B'
        if pct >= 70: return 'B-'
        if pct >= 65: return 'C+'
        if pct >= 60: return 'C'
        if pct >= 55: return 'C-'
        if pct >= 50: return 'D'
        return 'F'

    def grade_message(self):
        g = self.grade()
        messages = {
            'A+': 'Excellent Performance!', 'A': 'Outstanding!', 'A-': 'Great Job!',
            'B+': 'Very Good!', 'B': 'Good Work!', 'B-': 'Above Average',
            'C+': 'Not Bad!', 'C': 'Average', 'C-': 'Below Average',
            'D': 'Needs Improvement', 'F': 'Keep Practicing!'
        }
        return messages.get(g, 'Keep Going!')


class SessionAnswer(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    chosen_choice = models.ForeignKey(Choice, null=True, blank=True, on_delete=models.SET_NULL)
    is_correct = models.BooleanField(default=False)
    time_taken_ms = models.IntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.session.player_name} Q{self.question_id} {"✓" if self.is_correct else "✗"}'
