from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from . import bans
from .forms import DeleteAccountForm, ModeratorMessageForm, RegisterForm
from .models import ModeratorMessage, Profile


class AccountLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if bans.active_ban(user) is not None:
            self.request.session[bans.SESSION_KEY] = user.pk
            return redirect("account_suspended")
        self.request.session.pop(bans.SESSION_KEY, None)
        messages.success(self.request, f"Welcome back, {user.username}.")
        return super().form_valid(form)


class AccountLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, "You have been logged out.")
        return response


@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome, {user.username}. Your account is ready.")
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form})


@sensitive_post_parameters("password")
@login_required
@require_http_methods(["GET", "POST"])
def delete_account(request):
    form = DeleteAccountForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.info(request, "Your account has been deleted.")
        return redirect("home")
    return render(request, "accounts/delete_account.html", {"form": form})


MAX_OPEN_MESSAGES = 3


@require_http_methods(["GET", "POST"])
def account_suspended(request):
    if request.user.is_authenticated:
        request.session.pop(bans.SESSION_KEY, None)
        return redirect("home")
    pk = request.session.get(bans.SESSION_KEY)
    profile = Profile.objects.filter(user_id=pk, banned=True).select_related("user").first() if pk else None
    if profile is None:
        if pk:
            del request.session[bans.SESSION_KEY]
            messages.info(request, "Your account is no longer suspended. You can log in again.")
        return redirect("login")
    open_messages = ModeratorMessage.objects.filter(user=profile.user, handled=False).count()
    form = ModeratorMessageForm(request.POST or None)
    if request.method == "POST":
        if open_messages >= MAX_OPEN_MESSAGES:
            messages.error(request, "You already sent several messages. The moderators will read them.")
            return redirect("account_suspended")
        if form.is_valid():
            message = form.save(commit=False)
            message.user = profile.user
            message.save()
            messages.success(request, "Your message has been sent to the moderators.")
            return redirect("account_suspended")
    return render(request, "accounts/suspended.html", {
        "profile": profile,
        "form": form,
        "can_write": open_messages < MAX_OPEN_MESSAGES,
    })
