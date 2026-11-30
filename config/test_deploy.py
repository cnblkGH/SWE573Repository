from django.conf import settings
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .deploy import allowed_hosts, https_settings, static_backend, trusted_origins

RENDER = {"RENDER_EXTERNAL_HOSTNAME": "indigenous-crafts.onrender.com"}


class DeploySettingsTests(SimpleTestCase):
    def test_hosts_for_development(self):
        self.assertEqual(allowed_hosts({}), ["localhost", "127.0.0.1"])
        self.assertEqual(trusted_origins({}), [])

    def test_render_address_is_added(self):
        env = {"ALLOWED_HOSTS": "localhost", **RENDER}
        self.assertEqual(allowed_hosts(env), ["localhost", "indigenous-crafts.onrender.com"])
        self.assertEqual(trusted_origins(env), ["https://indigenous-crafts.onrender.com"])

    def test_extra_hosts_and_origins_from_the_environment(self):
        env = {"ALLOWED_HOSTS": " crafts.example.org , localhost ", "CSRF_TRUSTED_ORIGINS": "https://crafts.example.org"}
        self.assertEqual(allowed_hosts(env), ["crafts.example.org", "localhost"])
        self.assertEqual(trusted_origins(env), ["https://crafts.example.org"])

    def test_https_settings_only_when_asked_for(self):
        self.assertEqual(https_settings({}), {})
        self.assertEqual(https_settings({"HTTPS_ONLY": "False"}), {})
        values = https_settings({"HTTPS_ONLY": "True"})
        self.assertTrue(values["SECURE_SSL_REDIRECT"])
        self.assertTrue(values["SESSION_COOKIE_SECURE"])
        self.assertTrue(values["CSRF_COOKIE_SECURE"])
        self.assertEqual(values["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 3600)

    def test_hsts_length_can_be_raised(self):
        values = https_settings({"HTTPS_ONLY": "True", "SECURE_HSTS_SECONDS": "31536000"})
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 31536000)

    def test_static_files_are_versioned_only_without_debug(self):
        self.assertEqual(static_backend(False), "whitenoise.storage.CompressedManifestStaticFilesStorage")
        self.assertEqual(static_backend(True), "django.contrib.staticfiles.storage.StaticFilesStorage")

    def test_whitenoise_comes_right_after_the_security_middleware(self):
        middleware = settings.MIDDLEWARE
        self.assertEqual(middleware.index("whitenoise.middleware.WhiteNoiseMiddleware"), 1)
        self.assertEqual(middleware[0], "django.middleware.security.SecurityMiddleware")

    def test_password_rules_are_on(self):
        self.assertEqual(len(settings.AUTH_PASSWORD_VALIDATORS), 4)


@override_settings(**https_settings({"HTTPS_ONLY": "True"}))
class HttpsOnlyTests(TestCase):
    def test_http_is_redirected_to_https(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 301)
        self.assertTrue(response["Location"].startswith("https://"))

    def test_https_through_the_proxy_is_served_with_hsts(self):
        response = self.client.get(reverse("home"), HTTP_X_FORWARDED_PROTO="https")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Strict-Transport-Security"], "max-age=3600; includeSubDomains")

    def test_cookies_are_secure(self):
        User.objects.create_user("ayse", password="Str0ng-pass-word!")
        response = self.client.post(
            reverse("login"),
            {"username": "ayse", "password": "Str0ng-pass-word!"},
            HTTP_X_FORWARDED_PROTO="https",
        )
        self.assertTrue(response.cookies["sessionid"]["secure"])
        self.assertTrue(response.cookies["csrftoken"]["secure"])


class WeakPasswordTests(TestCase):
    def test_weak_password_is_refused_with_the_real_settings(self):
        response = self.client.post(reverse("register"), {
            "username": "newuser",
            "email": "new@example.com",
            "password1": "12345678",
            "password2": "12345678",
        })
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertFalse(User.objects.filter(username="newuser").exists())
