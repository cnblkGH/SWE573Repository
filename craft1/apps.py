from django.apps import AppConfig


class Craft1Config(AppConfig):
    name = 'craft1'

    def ready(self):
        from . import signals

        signals.connect()


