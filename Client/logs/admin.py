from django.contrib import admin
from .models import PrintJob,ImportStatus,PrintServer
# Register your models here.
admin.site.register(ImportStatus)
admin.site.register(PrintJob)
admin.site.register(PrintServer)