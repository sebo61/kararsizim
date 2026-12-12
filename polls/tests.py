from django.test import TestCase


class SkeletonTests(TestCase):
    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kararsızım çalışıyor")
