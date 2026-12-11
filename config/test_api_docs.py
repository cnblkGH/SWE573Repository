import re

from django.test import TestCase
from django.urls import URLResolver, get_resolver, resolve, Resolver404

from config.views import OPENAPI_FILE

OPENAPI_TEXT = OPENAPI_FILE.read_text(encoding="utf-8")
DOCUMENTED = re.findall(r"^  (/\S*):\s*$", OPENAPI_TEXT, flags=re.MULTILINE)


def site_routes(patterns=None, prefix=""):
    if patterns is None:
        patterns = get_resolver().url_patterns
    for entry in patterns:
        route = prefix + str(entry.pattern)
        if isinstance(entry, URLResolver):
            if route == "admin/":
                yield route
            else:
                yield from site_routes(entry.url_patterns, route)
        else:
            yield route


def as_openapi_path(route):
    return "/" + re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", route)


class OpenApiCoverageTests(TestCase):
    def test_every_url_of_the_site_is_documented(self):
        missing = [
            as_openapi_path(route)
            for route in site_routes()
            if as_openapi_path(route) not in DOCUMENTED
        ]
        self.assertEqual(missing, [])

    def test_every_documented_path_exists(self):
        unknown = []
        for path in DOCUMENTED:
            if path.startswith("/media/"):
                continue
            try:
                resolve(re.sub(r"\{\w+\}", "1", path))
            except Resolver404:
                unknown.append(path)
        self.assertEqual(unknown, [])

    def test_the_file_is_openapi_3(self):
        self.assertTrue(OPENAPI_TEXT.startswith("openapi: 3."))
        self.assertIn("/crafts/map-data/", DOCUMENTED)


class ApiDocsPageTests(TestCase):
    def test_docs_page_loads_swagger_ui_with_integrity_hashes(self):
        response = self.client.get("/api/docs/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "swagger-ui-bundle.js")
        self.assertContains(response, 'integrity="sha256-', count=2)

    def test_try_it_out_allows_post_with_the_csrf_token(self):
        response = self.client.get("/api/docs/")
        self.assertContains(response, 'supportedSubmitMethods: ["get", "head", "post"]')
        self.assertContains(response, 'request.headers["X-CSRFToken"] = csrfToken();')
        self.assertContains(response, 'request.headers["Accept"] = "application/json";')

    def test_the_csrf_form_field_is_dropped_so_the_header_counts(self):
        response = self.client.get("/api/docs/")
        self.assertContains(response, 'const field = "csrfmiddlewaretoken";')
        self.assertContains(response, "dropFormToken(request);")

    def test_the_docs_page_sets_the_csrf_cookie(self):
        response = self.client.get("/api/docs/")
        self.assertIn("csrftoken", response.cookies)
        self.assertContains(response, "/api/openapi.yaml")

    def test_yaml_file_is_served(self):
        response = self.client.get("/api/openapi.yaml")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/yaml"))
        self.assertEqual(response.content, OPENAPI_FILE.read_bytes())

    def test_only_get_and_head(self):
        self.assertEqual(self.client.post("/api/openapi.yaml").status_code, 405)
        self.assertEqual(self.client.post("/api/docs/").status_code, 405)

    def test_footer_links_to_the_docs(self):
        self.assertContains(self.client.get("/"), 'href="/api/docs/"')
