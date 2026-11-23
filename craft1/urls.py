from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('crafts/map-data/', views.craft_map_data, name='craft_map_data'),
    path('crafts/<int:pk>/', views.craft_detail, name='craft_detail'),
]
