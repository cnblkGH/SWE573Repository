from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('crafts/<int:pk>/', views.craft_detail, name='craft_detail'),
]
