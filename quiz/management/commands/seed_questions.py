from django.core.management.base import BaseCommand
from quiz.models import Category, Question, Choice


SAMPLE_DATA = [
    {
        'category': 'Python', 'icon': '🐍',
        'questions': [
            {'text': 'What does ORM stand for?', 'difficulty': 'Easy', 'explanation': 'ORM = Object-Relational Mapper — maps Python objects to DB tables.',
             'choices': [('A','Object-Relational Mapper','✓'),('B','Open Runtime Model',''),('C','Optional Record Manager',''),('D','Ordered Request Method','')], 'correct': 'A'},
            {'text': 'Which built-in function returns the length of an object?', 'difficulty': 'Easy', 'explanation': 'len() returns the number of items in a container.',
             'choices': [('A','size()',''),('B','count()',''),('C','len()','✓'),('D','length()','')], 'correct': 'C'},
            {'text': 'What keyword is used to define a function in Python?', 'difficulty': 'Easy', 'explanation': 'The def keyword is used to define a function.',
             'choices': [('A','func',''),('B','define',''),('C','function',''),('D','def','✓')], 'correct': 'D'},
        ]
    },
    {
        'category': 'Django', 'icon': '🟢',
        'questions': [
            {'text': 'What is the default development database in Django?', 'difficulty': 'Easy', 'explanation': 'Django uses SQLite by default — zero configuration needed for development.',
             'choices': [('A','MySQL',''),('B','PostgreSQL',''),('C','MongoDB',''),('D','SQLite','✓')], 'correct': 'D'},
            {'text': 'Which ASGI server does Django recommend for WebSocket support?', 'difficulty': 'Medium', 'explanation': 'Daphne is the official ASGI server for Django Channels, supporting both HTTP and WebSockets.',
             'choices': [('A','Gunicorn',''),('B','uWSGI',''),('C','Daphne','✓'),('D','Uvicorn','')], 'correct': 'C'},
            {'text': 'What does Django Channels add to Django?', 'difficulty': 'Medium', 'explanation': 'Django Channels extends Django to handle WebSockets and other async protocols.',
             'choices': [('A','GraphQL support',''),('B','WebSocket and async protocol support','✓'),('C','REST API generation',''),('D','Caching layer','')], 'correct': 'B'},
        ]
    },
    {
        'category': 'Web Dev', 'icon': '🌐',
        'questions': [
            {'text': 'What does WASM stand for?', 'difficulty': 'Easy', 'explanation': 'WebAssembly (WASM) is a binary instruction format for a stack-based virtual machine, enabling near-native performance in browsers.',
             'choices': [('A','Web Application Server Module',''),('B','WebAssembly','✓'),('C','Web Automated State Machine',''),('D','Wide Area Service Management','')], 'correct': 'B'},
            {'text': 'Which library handles WebSockets in Django?', 'difficulty': 'Medium', 'explanation': 'Django Channels provides WebSocket support using the ASGI protocol.',
             'choices': [('A','Django REST Framework',''),('B','Celery',''),('C','Django Channels','✓'),('D','Twisted','')], 'correct': 'C'},
            {'text': 'What does HTMX allow you to do?', 'difficulty': 'Medium', 'explanation': 'HTMX allows you to access modern browser features like AJAX, WebSockets directly from HTML attributes.',
             'choices': [('A','Write server-side code in HTML',''),('B','Access AJAX and WebSockets from HTML attributes','✓'),('C','Replace all JavaScript',''),('D','Pre-compile templates','')], 'correct': 'B'},
        ]
    },
    {
        'category': 'AI / CV', 'icon': '🤖',
        'questions': [
            {'text': 'Which Python library powers the hand-tracking in the original desktop version of this game?', 'difficulty': 'Medium', 'explanation': 'MediaPipe is a cross-platform ML pipeline framework by Google, used for hand landmark detection.',
             'choices': [('A','OpenCV',''),('B','MediaPipe','✓'),('C','TensorFlow',''),('D','PyTorch','')], 'correct': 'B'},
            {'text': 'In the web version of the game, where does MediaPipe hand tracking run?', 'difficulty': 'Medium', 'explanation': 'MediaPipe Tasks Vision JS compiles to WebAssembly and runs entirely in the browser — no video data leaves the device.',
             'choices': [('A','On the Django server',''),('B','On a dedicated ML server',''),('C','In the browser via WebAssembly','✓'),('D','On a cloud API','')], 'correct': 'C'},
        ]
    },
    {
        'category': 'DevOps', 'icon': '⚙️',
        'questions': [
            {'text': 'Which static file serving library does this project use on Django?', 'difficulty': 'Easy', 'explanation': 'WhiteNoise allows Django to serve static files efficiently without a separate CDN for small applications.',
             'choices': [('A','Nginx',''),('B','WhiteNoise','✓'),('C','Apache',''),('D','Cloudfront','')], 'correct': 'B'},
            {'text': 'What environment variable configures the production database connection?', 'difficulty': 'Medium', 'explanation': 'DATABASE_URL is the standard 12-factor app variable for database connection strings, parsed by django-environ.',
             'choices': [('A','DB_CONNECTION',''),('B','POSTGRES_URL',''),('C','DATABASE_URL','✓'),('D','DB_HOST','')], 'correct': 'C'},
        ]
    },
]


class Command(BaseCommand):
    help = 'Seed the database with sample quiz questions'

    def handle(self, *args, **options):
        count = 0
        for cat_data in SAMPLE_DATA:
            cat, _ = Category.objects.get_or_create(
                name=cat_data['category'],
                defaults={'icon': cat_data['icon']}
            )
            for q_data in cat_data['questions']:
                if Question.objects.filter(text=q_data['text']).exists():
                    continue
                q = Question.objects.create(
                    category=cat,
                    text=q_data['text'],
                    difficulty=q_data['difficulty'],
                    explanation=q_data['explanation'],
                )
                for label, text, _ in q_data['choices']:
                    is_correct = (label == q_data['correct'])
                    Choice.objects.create(question=q, label=label, text=text, is_correct=is_correct)
                count += 1

        self.stdout.write(self.style.SUCCESS(f'Seeded {count} questions successfully.'))
