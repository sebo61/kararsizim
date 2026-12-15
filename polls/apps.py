from django.apps import AppConfig
from django.db.models.signals import post_migrate


class PollsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'polls'

    def ready(self):
        from .db import enable_rls_after_migrate

        # sender=self: tüm uygulamaların migration'ları bittikten sonra bir kez çalışır.
        post_migrate.connect(enable_rls_after_migrate, sender=self, dispatch_uid="polls_enable_rls")
