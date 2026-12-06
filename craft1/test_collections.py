from django.contrib.messages import get_messages
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import Collection, CollectionItem, Craft
from .tests import CraftTestBase


class CollectionTestBase(CraftTestBase):
    def setUp(self):
        super().setUp()
        self.kilim = self.make_craft(name="Anatolian kilim")
        self.plate = self.make_craft(name="Kütahya plate", author=self.other)
        self.client.force_login(self.other)

    def save(self, craft, **data):
        return self.client.post(reverse("save_to_collection", args=[craft.pk]), data)

    def messages(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]

    def names(self, collection):
        response = self.client.get(collection.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        return [craft.name for craft in response.context["crafts"].object_list]


class SaveTests(CollectionTestBase):
    def test_saving_to_a_new_collection(self):
        response = self.save(self.kilim, new_name="Lesson: Türkiye")
        self.assertRedirects(response, f"{self.kilim.get_absolute_url()}#save")
        collection = Collection.objects.get()
        self.assertEqual((collection.name, collection.owner, collection.public), ("Lesson: Türkiye", self.other, False))
        self.assertEqual(self.names(collection), ["Anatolian kilim"])
        self.assertIn('Saved to "Lesson: Türkiye".', self.messages(response))
        page = self.client.get(self.kilim.get_absolute_url())
        self.assertContains(page, "Saved in:")
        self.assertContains(page, collection.get_absolute_url())

    def test_saving_to_an_existing_collection_newest_first(self):
        collection = Collection.objects.create(owner=self.other, name="Lesson: Türkiye")
        self.save(self.kilim, collection=collection.pk)
        self.save(self.plate, new_name="lesson:  türkiye")
        self.assertEqual(Collection.objects.count(), 1)
        self.assertEqual(self.names(collection), ["Kütahya plate", "Anatolian kilim"])

    def test_saving_twice_keeps_one(self):
        self.save(self.kilim, new_name="Favourites")
        response = self.save(self.kilim, new_name="Favourites")
        self.assertEqual(CollectionItem.objects.count(), 1)
        self.assertIn('"Anatolian kilim" is already in "Favourites".', self.messages(response))

    def test_a_collection_or_a_name_is_needed_but_not_both(self):
        collection = Collection.objects.create(owner=self.other, name="Favourites")
        response = self.save(self.kilim)
        self.assertIn("Choose a collection or type a name for a new one.", self.messages(response))
        response = self.save(self.kilim, collection=collection.pk, new_name="Other")
        self.assertIn("Choose a collection or type a new name, not both.", self.messages(response))
        self.assertFalse(CollectionItem.objects.exists())

    def test_someone_elses_collection_cant_be_chosen(self):
        theirs = Collection.objects.create(owner=self.owner, name="Hers")
        self.save(self.kilim, collection=theirs.pk)
        self.assertFalse(CollectionItem.objects.exists())

    def test_visitors_and_hidden_crafts(self):
        Craft.objects.filter(pk=self.kilim.pk).update(is_hidden=True)
        self.assertEqual(self.save(self.kilim, new_name="Favourites").status_code, 404)
        self.client.logout()
        response = self.save(self.plate, new_name="Favourites")
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Collection.objects.exists())
        self.assertNotContains(self.client.get(self.plate.get_absolute_url()), 'id="save"')


class VisibilityTests(CollectionTestBase):
    def setUp(self):
        super().setUp()
        self.private = Collection.objects.create(owner=self.other, name="Ideas")
        self.public = Collection.objects.create(owner=self.other, name="Lesson: Türkiye", public=True)
        for collection in [self.private, self.public]:
            CollectionItem.objects.create(collection=collection, craft=self.kilim)

    def test_a_private_collection_is_404_for_everyone_but_its_owner(self):
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 200)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(self.public.get_absolute_url()).status_code, 200)

    def test_the_profile_lists_public_collections_and_the_owner_sees_private_ones(self):
        url = reverse("profile", args=[self.other.username])
        own = self.client.get(url)
        self.assertEqual([c.name for c in own.context["collections"]], ["Ideas", "Lesson: Türkiye"])
        self.assertContains(own, "Private")
        self.client.logout()
        visitor = self.client.get(url)
        self.assertEqual([c.name for c in visitor.context["collections"]], ["Lesson: Türkiye"])
        self.assertNotContains(visitor, "Ideas")

    def test_hidden_crafts_are_shown_only_to_those_who_may_see_them(self):
        Craft.objects.filter(pk=self.kilim.pk).update(is_hidden=True)
        CollectionItem.objects.create(collection=self.public, craft=self.plate)
        self.client.logout()
        self.assertEqual(self.names(self.public), ["Kütahya plate"])
        self.client.force_login(self.owner)
        self.assertEqual(self.names(self.public), ["Kütahya plate", "Anatolian kilim"])
        profile = self.client.get(reverse("profile", args=[self.other.username]))
        self.assertContains(profile, "1 craft<")

    def test_the_query_count_does_not_grow(self):
        def count():
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.public.get_absolute_url())
            return len(context.captured_queries)

        small = count()
        for number in range(5):
            craft = self.make_craft(name=f"Rug {number}")
            CollectionItem.objects.create(collection=self.public, craft=craft)
        self.assertEqual(count(), small)


class ChangeTests(CollectionTestBase):
    def setUp(self):
        super().setUp()
        self.collection = Collection.objects.create(owner=self.other, name="Ideas", public=True)
        CollectionItem.objects.create(collection=self.collection, craft=self.kilim)
        CollectionItem.objects.create(collection=self.collection, craft=self.plate)
        self.edit_url = reverse("collection_edit", args=[self.collection.pk])
        self.remove_url = reverse("collection_remove", args=[self.collection.pk, self.kilim.pk])
        self.delete_url = reverse("collection_delete", args=[self.collection.pk])

    def test_renaming_and_making_private(self):
        response = self.client.post(self.edit_url, {"name": "Lesson: Türkiye"})
        self.assertRedirects(response, self.collection.get_absolute_url())
        self.collection.refresh_from_db()
        self.assertEqual((self.collection.name, self.collection.public), ("Lesson: Türkiye", False))

    def test_a_name_used_twice_is_refused(self):
        Collection.objects.create(owner=self.other, name="Favourites")
        response = self.client.post(self.edit_url, {"name": "favourites", "public": "on"})
        self.assertIn("You already have a collection with this name.", self.messages(response))
        self.collection.refresh_from_db()
        self.assertEqual(self.collection.name, "Ideas")

    def test_removing_a_craft(self):
        self.client.post(self.remove_url)
        self.assertEqual(self.names(self.collection), ["Kütahya plate"])
        self.assertTrue(Craft.objects.filter(pk=self.kilim.pk).exists())

    def test_deleting_the_collection_keeps_the_crafts(self):
        self.assertContains(self.client.get(self.delete_url), 'Delete "Ideas"?')
        response = self.client.post(self.delete_url)
        self.assertRedirects(response, f'{reverse("profile", args=[self.other.username])}#collections')
        self.assertFalse(Collection.objects.exists())
        self.assertEqual(Craft.objects.count(), 2)

    def test_only_the_owner_can_change_it(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.edit_url, {"name": "Mine"}).status_code, 403)
        self.assertEqual(self.client.post(self.remove_url).status_code, 403)
        self.assertEqual(self.client.post(self.delete_url).status_code, 403)
        self.assertNotContains(self.client.get(self.collection.get_absolute_url()), self.edit_url)
        Collection.objects.filter(pk=self.collection.pk).update(public=False)
        self.assertEqual(self.client.post(self.edit_url, {"name": "Mine"}).status_code, 404)
        self.client.logout()
        self.assertIn(reverse("login"), self.client.post(self.delete_url).url)
        self.collection.refresh_from_db()
        self.assertEqual(self.collection.name, "Ideas")
        self.assertEqual(self.collection.items.count(), 2)

    def test_collections_go_with_the_account_and_items_with_the_craft(self):
        self.kilim.delete()
        self.assertEqual(self.collection.items.count(), 1)
        self.other.delete()
        self.assertFalse(Collection.objects.exists())
