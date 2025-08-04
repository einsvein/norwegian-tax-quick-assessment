from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.index, name='index'),
    path('quick-assessment/', views.quick_assessment, name='quick_assessment'),
]