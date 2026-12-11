from django.contrib import admin

from .models import Quest, UserProgress

admin.site.register(UserProgress)
admin.site.register(Quest)
