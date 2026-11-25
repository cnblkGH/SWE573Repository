# AI output 09: accounts (#24)

The AI assistant's explanations and code snippets for #24, saved unchanged. Part 1 explains what the issue needs; part 2 has the snippets that came up while building it. What was implemented is in [AI_Development_Log.md](../AI_Development_Log.md), entry 9.

# Part 1: what the issue needs

## 1. Use Django's auth, don't write your own

Django already has everything for accounts: the `User` model, password hashing, `login()` / `logout()`, `LoginView`, `LogoutView`, `UserCreationForm` and the `@login_required` decorator. Writing your own login is the classic place for security bugs (timing attacks, storing passwords wrongly, open redirects). Use the built-in pieces and only add what the use cases ask for.

A custom user model isn't needed here: username, email and password are all on the built-in `User`. The architecture doc already decided that. (A custom user model has to be set up before the first migration; switching later is painful. Since we don't need extra fields, the built-in one is the right call.)

Put it in its own `accounts` app. It has no models, only forms, views, URLs and templates.

## 2. Passwords (NFR-02)

`User.set_password()` and `create_user()` never store the password itself. Django stores a string like `pbkdf2_sha256$<iterations>$<salt>$<hash>`: the algorithm, a work factor, a random salt and the hash. `check_password()` hashes what was typed and compares. `UserCreationForm.save()` calls `set_password()`, so as long as you save through the form, NFR-02 is met.

`AUTH_PASSWORD_VALIDATORS` in settings (already there from `startproject`) is what rejects weak passwords: too similar to the username, shorter than 8, a common password, only digits. `UserCreationForm` runs them for you and puts the messages on the second password field.

## 3. Register (UC-04)

Subclass `UserCreationForm` and add a required `email`. Two things it doesn't do for you:

- **email is optional on `User`** (`blank=True`), so declare it on the form as a required `EmailField`
- **email isn't unique on `User`**, so check it yourself in `clean_email()`, with `email__iexact` so `Ayse@Mail.com` and `ayse@mail.com` count as the same

The username is already checked case-insensitively by `UserCreationForm` ("A user with that username already exists.").

After a successful save, call `login(request, user)` so the user doesn't have to log in again (US-07), add a message, and redirect to the home page.

When the form has errors, Django doesn't put the passwords back into the page (`PasswordInput` doesn't render its value). That's exactly UC-04 3a: everything stays filled except the passwords.

## 4. Log in and log out (UC-05)

`LoginView` with your own template is enough. Things to know:

- **`next`**: `@login_required` sends visitors to `/accounts/login/?next=/the/page/`. `LoginView` reads `next` and goes back there after login. It only accepts addresses on the same site (`url_has_allowed_host_and_scheme`), so `?next=https://evil.example` can't turn your login page into a phishing redirect. Put `<input type="hidden" name="next" value="{{ next }}">` in the form so it survives the POST.
- **the header link** can add `?next={{ request.get_full_path|urlencode }}`, so "Log in" from a craft page comes back to that craft page. Don't add it on the login and register pages themselves, or you get `next` pointing to the login page.
- **one error message**: `AuthenticationForm` says "Please enter a correct username and password" whether the username or the password was wrong. Don't change that; saying which one was wrong tells an attacker which usernames exist.
- **`redirect_authenticated_user = True`** sends logged-in users away from the login page.

`LogoutView` only accepts **POST** since Django 5. A plain logout link (GET) could be triggered by any page, e.g. an `<img src="/accounts/logout/">` on another site. So "Log out" is a small form with `{% csrf_token %}` and a button. A button styled as a dropdown item looks like a link anyway.

Settings: `LOGIN_URL = "login"` (where `@login_required` sends people), `LOGIN_REDIRECT_URL = "home"` (after login without `next`), `LOGOUT_REDIRECT_URL = "home"`. They accept URL names.

## 5. Delete account

The data model already says what happens: crafts stay (`author` is `SET_NULL`, shown as "deleted user"), stories and reports go (`CASCADE`). So the view only has to call `user.delete()`; the database does the rest.

Two safeguards:

- ask for the **password** again. Someone at a computer that was left logged in shouldn't be able to delete the account with one click
- only delete on **POST**, after the form is valid. A GET shows the page and the warning

Call `logout(request)` before `user.delete()`, then redirect home.

## 6. Messages

`django.contrib.messages` is already installed, and `base.html` already shows messages as Bootstrap alerts. `messages.success(request, "...")` before the redirect is all it takes. Messages are stored in a cookie by default, so a message added right after `logout()` still shows on the next page.

## 7. Forms and accessibility

- crispy forms renders each field with its `<label>`, help text and error under the field
- the password help text from Django is a list of the rules; leave it visible on the register page so people know them before submitting
- after a failed submit, a screen reader user lands on a reloaded page and doesn't know anything went wrong. An **error summary** at the top of the form, with `role="alert"`, a link to each field with an error, and focus moved to it, fixes that. Make it a small include so the craft form (#25) can reuse it
- `autocomplete` attributes (`username`, `email`, `new-password`, `current-password`) let password managers fill the right fields. Django's auth forms already set them except on your own email field

## 8. Security odds and ends

- `@sensitive_post_parameters("password1", "password2")` on your own views keeps the passwords out of error reports if something crashes. `LoginView` already has it
- `LoginView` and `LogoutView` already have CSRF protection and `never_cache`
- not in this issue: limiting login attempts (a package like django-axes), password reset and email verification (both need a mail server). Fine for this project; worth a line in the final SRS

## 9. Tests

- register: the user exists, the email is saved, the user is logged in, redirect home
- the stored password is not the plain password, and `check_password()` works
- username and email already used, in a different case
- weak password, different passwords, missing email
- the form keeps the username and email but not the password
- login: back to `next`; without `next` home; `next` to another site is ignored
- wrong password and unknown username give the same message
- logout: GET gives 405, POST logs out
- the header for a visitor, a user and staff
- delete account: needs login, wrong password keeps it, right password deletes and logs out, crafts stay with no author, stories and reports are gone

`self.client.force_login(user)` logs a user in for a test without going through the form. `self.client.session["_auth_user_id"]` tells you who is logged in.

# Part 2: snippets while building

## 10. The register form

```python
class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="Email", max_length=254)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email
```

`Meta(UserCreationForm.Meta)` keeps the parent's settings (like the username field class) and only changes `fields`. The two password fields aren't model fields, so they don't go in `fields`; the parent form adds them.

## 11. The register view

```python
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
```

`request.POST or None` gives an unbound form on GET (no errors shown) and a bound one on POST.

## 12. Login and logout views

```python
class AccountLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True
```

```python
urlpatterns = [
    path("login/", views.AccountLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
```

For a message after logout, subclass `LogoutView` and add it after `super().post(...)`.

## 13. Log out as a form

```html
<form method="post" action="{% url 'logout' %}">
    {% csrf_token %}
    <button type="submit" class="dropdown-item">Log out</button>
</form>
```

## 14. Checking the password before deleting

```python
class DeleteAccountForm(forms.Form):
    password = forms.CharField(label="Password", strip=False, widget=forms.PasswordInput)

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("The password is not correct.")
        return password
```

`strip=False`: a password may start or end with a space, so don't trim it.

## 15. Error summary

```html
{% if form.errors %}
    <div class="alert alert-danger" role="alert" id="form-errors" tabindex="-1">
        <ul class="mb-0">
            {% for error in form.non_field_errors %}<li>{{ error }}</li>{% endfor %}
            {% for field in form %}{% for error in field.errors %}
                <li><a href="#{{ field.id_for_label }}">{{ field.label }}</a>: {{ error }}</li>
            {% endfor %}{% endfor %}
        </ul>
    </div>
    <script>document.getElementById("form-errors").focus();</script>
{% endif %}
```

`tabindex="-1"` lets the script focus the box without adding it to the Tab order. If you use `{{ form|crispy }}`, it also prints the non-field errors, so the login error would show twice; render the fields one by one with `{{ field|as_crispy_field }}` instead.

## 16. The header login link with `next`

```html
<a class="nav-link" href="{% url 'login' %}?next={{ request.get_full_path|urlencode }}">Log in</a>
```

`request.resolver_match.url_name` tells you which page you're on, to leave `next` out on the login and register pages.

## 17. Turning the password rules off for now

To try things out with short passwords like `test` while developing, empty the list in settings:

```python
AUTH_PASSWORD_VALIDATORS = []
```

Nothing else changes: passwords are still hashed (NFR-02), both password fields still have to match, and they're still required. Only the strength rules are gone, and Django's help text under the password field disappears with them, since it's built from the same list.

The test for weak passwords would now fail, so give that one test the rules back with `@override_settings(AUTH_PASSWORD_VALIDATORS=[...])`. It keeps checking that the form shows the rules' messages, and it doesn't need changing when the rules come back.

This must not stay like that on the deployed site: put the four validators back before deployment (#32).
