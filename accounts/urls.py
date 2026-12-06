from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.AccountLoginView.as_view(), name="login"),
    path("logout/", views.AccountLogoutView.as_view(), name="logout"),
    path("delete/", views.delete_account, name="delete_account"),
    path("suspended/", views.account_suspended, name="account_suspended"),
]
