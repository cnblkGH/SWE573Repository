from django.test import Client
from django.urls import reverse

from .models import Activity, Appreciation, Collection, Comment
from .tests import CraftTestBase

JSON = {"Accept": "application/json"}


class JsonApiTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.kilim = self.make_craft(name="Anatolian kilim")
        self.plate = self.make_craft(name="Kütahya plate")

    def post(self, name, craft, data=None, headers=JSON):
        return self.client.post(reverse(name, args=[craft.pk]), data or {}, headers=headers)


class CommentJsonTests(JsonApiTestBase):
    def test_a_comment_answers_with_the_comment(self):
        self.client.force_login(self.other)
        response = self.post("comment_add", self.kilim, {"text": "Is the border woven separately?"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response["Content-Type"], "application/json")
        comment = Comment.objects.get()
        data = response.json()
        self.assertEqual(data["comment"]["id"], comment.pk)
        self.assertEqual(data["comment"]["text"], "Is the border woven separately?")
        self.assertEqual(data["comment"]["url"], comment.get_absolute_url())
        self.assertEqual(data["comment"]["author"], {"username": "mehmet", "name": "mehmet", "url": "/users/mehmet/"})
        self.assertEqual(data["craft"], {"id": self.kilim.pk, "name": "Anatolian kilim", "url": self.kilim.get_absolute_url()})
        self.assertEqual(data["comments_on_craft"], 1)
        self.assertTrue(Activity.objects.filter(user=self.owner, kind=Activity.Kind.COMMENT).exists())

    def test_an_empty_comment_answers_with_the_errors(self):
        self.client.force_login(self.other)
        response = self.post("comment_add", self.kilim, {"text": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("text", response.json()["errors"])
        self.assertFalse(Comment.objects.exists())

    def test_the_browser_still_gets_the_redirect(self):
        self.client.force_login(self.other)
        response = self.post("comment_add", self.kilim, {"text": "Lovely"}, headers={"Accept": "text/html,*/*;q=0.8"})
        self.assertRedirects(response, Comment.objects.get().get_absolute_url())


class SaveJsonTests(JsonApiTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.other)

    def test_saving_to_a_new_collection(self):
        response = self.post("save_to_collection", self.kilim, {"new_name": "Lesson: weaving"})
        self.assertEqual(response.status_code, 201)
        collection = Collection.objects.get()
        data = response.json()
        self.assertTrue(data["added"])
        self.assertEqual(data["collection"]["id"], collection.pk)
        self.assertEqual(data["collection"]["name"], "Lesson: weaving")
        self.assertFalse(data["collection"]["public"])
        self.assertTrue(data["collection"]["created"])
        self.assertEqual([craft["name"] for craft in data["collection"]["crafts"]], ["Anatolian kilim"])

    def test_the_same_name_reuses_the_collection_newest_first(self):
        self.post("save_to_collection", self.kilim, {"new_name": "Lesson: weaving"})
        response = self.post("save_to_collection", self.plate, {"new_name": "lesson: WEAVING"})
        data = response.json()
        self.assertEqual(response.status_code, 201)
        self.assertFalse(data["collection"]["created"])
        self.assertEqual([craft["name"] for craft in data["collection"]["crafts"]], ["Kütahya plate", "Anatolian kilim"])
        self.assertEqual(Collection.objects.count(), 1)

    def test_saving_twice_answers_not_added(self):
        self.post("save_to_collection", self.kilim, {"new_name": "Lesson: weaving"})
        collection = Collection.objects.get()
        response = self.post("save_to_collection", self.kilim, {"collection": collection.pk})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["added"])

    def test_neither_a_collection_nor_a_name_answers_with_the_errors(self):
        response = self.post("save_to_collection", self.kilim)
        self.assertEqual(response.status_code, 400)
        self.assertIn("__all__", response.json()["errors"])
        self.assertFalse(Collection.objects.exists())


class AppreciateJsonTests(JsonApiTestBase):
    def test_appreciating_answers_with_the_state(self):
        self.client.force_login(self.other)
        first = self.post("appreciate", self.kilim).json()
        second = self.post("appreciate", self.kilim).json()
        self.assertEqual(first, {"craft": {"id": self.kilim.pk, "name": "Anatolian kilim", "url": self.kilim.get_absolute_url()}, "appreciated": True, "appreciations": 1})
        self.assertEqual(second["appreciations"], 1)

    def test_taking_it_back(self):
        self.client.force_login(self.other)
        self.post("appreciate", self.kilim)
        data = self.post("unappreciate", self.kilim).json()
        self.assertEqual((data["appreciated"], data["appreciations"]), (False, 0))

    def test_your_own_craft_is_refused(self):
        self.client.force_login(self.owner)
        response = self.post("appreciate", self.kilim)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"error": "You can't appreciate your own craft."})
        self.assertFalse(Appreciation.objects.exists())


class NotLoggedInJsonTests(JsonApiTestBase):
    def test_every_json_action_answers_403_and_changes_nothing(self):
        for name, data in [
            ("comment_add", {"text": "Hello"}),
            ("save_to_collection", {"new_name": "Mine"}),
            ("appreciate", {}),
            ("unappreciate", {}),
        ]:
            with self.subTest(name):
                response = self.post(name, self.kilim, data)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json(), {"error": "Log in to do this."})
        self.assertFalse(Comment.objects.exists())
        self.assertFalse(Collection.objects.exists())
        self.assertFalse(Appreciation.objects.exists())

    def test_a_browser_is_still_sent_to_the_login_page(self):
        url = reverse("appreciate", args=[self.kilim.pk])
        response = self.client.post(url)
        self.assertRedirects(response, f'{reverse("login")}?next={url}', fetch_redirect_response=False)


class CsrfHeaderTests(JsonApiTestBase):
    def setUp(self):
        super().setUp()
        self.browser = Client(enforce_csrf_checks=True)
        self.browser.force_login(self.other)
        self.browser.get(reverse("api_docs"))
        self.token = self.browser.cookies["csrftoken"].value

    def test_the_token_in_the_header_is_accepted(self):
        response = self.browser.post(
            reverse("appreciate", args=[self.kilim.pk]),
            headers={"Accept": "application/json", "X-CSRFToken": self.token},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["appreciated"])

    def test_without_the_token_the_request_is_refused(self):
        response = self.browser.post(reverse("appreciate", args=[self.kilim.pk]), headers=JSON)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Appreciation.objects.exists())

    def test_a_wrong_token_is_refused(self):
        response = self.browser.post(
            reverse("appreciate", args=[self.kilim.pk]),
            headers={"Accept": "application/json", "X-CSRFToken": "x" * 32},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Appreciation.objects.exists())
