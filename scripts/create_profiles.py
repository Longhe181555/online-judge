#!/usr/bin/env python3
"""
Create Profile objects for any User that doesn't yet have one.
Run this inside the web container: python scripts/create_profiles.py
"""
import sys
from django import setup
from django.db import transaction

# configure Django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dmoj.settings')
setup()

from django.contrib.auth import get_user_model
from judge.models.profile import Profile

User = get_user_model()

created = 0
with transaction.atomic():
    for u in User.objects.all():
        try:
            _ = u.profile
        except Exception:
            Profile.objects.create(user=u)
            created += 1

print(f'Created {created} profiles')
sys.exit(0)
