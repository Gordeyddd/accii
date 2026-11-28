import os

try:
    from celery import Celery

    # Set default Django settings module
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

    app = Celery('accii')

    # Read config from Django settings with CELERY_ namespace
    app.config_from_object('django.conf:settings', namespace='CELERY')

    # Auto-discover tasks in all installed apps
    app.autodiscover_tasks()


    @app.task(bind=True, ignore_result=True)
    def debug_task(self):
        print(f'Request: {self.request!r}')

except ImportError:
    app = None
