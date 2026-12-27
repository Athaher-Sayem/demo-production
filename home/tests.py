import io
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from PIL import Image

from .management.commands import seed_loadtest
from .models import NewsPost, StressImage


class HomePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        StressImage.objects.bulk_create(
            StressImage(title=f"Picture {i}", category="tech" if i < 70 else "food", image_path=f"home/{i}.jpg")
            for i in range(100)
        )

    def test_shows_one_page_of_images(self):
        response = self.client.get("/")
        self.assertEqual(len(response.context["images"]), 60)
        self.assertContains(response, "Page 1 of 2")

    def test_a_tab_shows_only_its_own_images(self):
        response = self.client.get("/?tab=food")
        self.assertEqual({image.category for image in response.context["images"]}, {"food"})

    def test_strange_page_numbers_do_not_break_the_page(self):
        for page in ("999", "-1", "abc", ""):
            self.assertEqual(self.client.get("/", {"page": page}).status_code, 200)

    def test_the_number_of_queries_does_not_grow(self):
        with self.assertNumQueries(5):
            self.client.get("/")


class SeedTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patcher = patch.object(seed_loadtest, "STATIC_LOADTEST", self.folder)
        patcher.start()
        self.addCleanup(patcher.stop)

    def seed(self):
        out = io.StringIO()
        call_command("seed_loadtest", images=6, stdout=out)
        return out.getvalue()

    def test_makes_real_images_of_about_one_megabyte(self):
        self.seed()
        files = list(self.folder.iterdir())
        self.assertEqual((len(files), StressImage.objects.count(), NewsPost.objects.count()), (6, 6, 40))
        with Image.open(files[0]) as image:
            self.assertEqual(image.size, (1600, 1200))
        self.assertTrue(700_000 < files[0].stat().st_size < 1_500_000)

    def test_a_restart_does_not_make_them_again(self):
        self.seed()
        self.assertIn("already there", self.seed())

    def test_a_missing_file_is_made_again(self):
        self.seed()
        next(self.folder.iterdir()).unlink()
        self.assertIn("Seeded 6 images", self.seed())
