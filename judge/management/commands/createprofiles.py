from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Create Profile objects for existing Users that do not have one.'

    def handle(self, *args, **options):
        User = get_user_model()
        created = 0
        for u in User.objects.all():
            try:
                _ = u.profile
            except Exception:
                from judge.models.profile import Profile
                Profile.objects.create(user=u)
                created += 1
        self.stdout.write(self.style.SUCCESS(f'Created {created} profiles'))
