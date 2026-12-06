from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('crafts/', views.craft_list, name='craft_list'),
    path('glossary/', views.glossary, name='glossary'),
    path('users/<str:username>/', views.profile, name='profile'),
    path('users/<str:username>/follow/', views.follow, name='follow'),
    path('users/<str:username>/unfollow/', views.unfollow, name='unfollow'),
    path('feed/', views.feed, name='feed'),
    path('crafts/map-data/', views.craft_map_data, name='craft_map_data'),
    path('crafts/add/', views.craft_add, name='craft_add'),
    path('crafts/<int:pk>/', views.craft_detail, name='craft_detail'),
    path('crafts/<int:pk>/edit/', views.craft_edit, name='craft_edit'),
    path('crafts/<int:pk>/delete/', views.craft_delete, name='craft_delete'),
    path('crafts/<int:pk>/story/', views.story_edit, name='story_edit'),
    path('crafts/<int:pk>/story/delete/', views.story_delete, name='story_delete'),
    path('crafts/<int:pk>/comments/', views.comment_add, name='comment_add'),
    path('crafts/<int:pk>/follow/', views.craft_follow, name='craft_follow'),
    path('crafts/<int:pk>/save/', views.save_to_collection, name='save_to_collection'),
    path('collections/<int:pk>/', views.collection_detail, name='collection_detail'),
    path('collections/<int:pk>/edit/', views.collection_edit, name='collection_edit'),
    path('collections/<int:pk>/remove/<int:craft_pk>/', views.collection_remove, name='collection_remove'),
    path('collections/<int:pk>/delete/', views.collection_delete, name='collection_delete'),
    path('crafts/<int:pk>/appreciate/', views.appreciate, name='appreciate'),
    path('crafts/<int:pk>/unappreciate/', views.unappreciate, name='unappreciate'),
    path('crafts/<int:pk>/unfollow/', views.craft_unfollow, name='craft_unfollow'),
    path('comments/<int:pk>/delete/', views.comment_delete, name='comment_delete'),
]
