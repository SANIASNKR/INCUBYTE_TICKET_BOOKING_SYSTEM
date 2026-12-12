from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()


class RegistrationTests(APITestCase):
    def test_protected_endpoint_without_token(self):
        response = self.client.get("/api/auth/protected/")

        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_with_token(self):
        User.objects.create_user(
            username="tokenuser",
            email="token@example.com",
            password="StrongPass123!"
        )

        response = self.client.post(
            "/api/auth/login/",
            {
                "username": "tokenuser",
                "password": "StrongPass123!"
            },
            format="json"
        )

        access_token = response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        protected_response = self.client.get(
            "/api/auth/protected/"
        )

        self.assertEqual(protected_response.status_code, 200)
        self.assertEqual(
            protected_response.data["username"],
            "tokenuser"
        )
        self.assertFalse(protected_response.data["is_staff"])
    
    def test_login_with_wrong_password(self):
        User.objects.create_user(
            username="loginuser",
            email="login@example.com",
            password="StrongPass123!"
        )

        data = {
            "username": "loginuser",
            "password": "WrongPassword123!"
        }

        response = self.client.post(
            "/api/auth/login/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 401)
    
    def test_user_can_login(self):
        User.objects.create_user(
            username="loginuser",
            email="login@example.com",
            password="StrongPass123!"
        )

        data = {
            "username": "loginuser",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/login/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_refresh_token_returns_new_access_token(self):
        User.objects.create_user(
            username="refreshuser",
            email="refresh@example.com",
            password="StrongPass123!"
        )
        login_response = self.client.post(
            "/api/auth/login/",
            {"username": "refreshuser", "password": "StrongPass123!"},
            format="json"
        )

        response = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": login_response.data["refresh"]},
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)


    def test_duplicate_username(self):
        User.objects.create_user(
            username="sania123",
            email="first@example.com",
            password="StrongPass123!"
        )

        data = {
            "username": "sania123",
            "email": "second@example.com",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_email(self):
        User.objects.create_user(
            username="firstuser",
            email="sania@example.com",
            password="StrongPass123!"
        )

        data = {
            "username": "seconduser",
            "email": "sania@example.com",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_weak_password(self):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password": "123"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_username(self):
        data = {
            "email": "new@example.com",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_email(self):
        data = {
            "username": "newuser",
            "email": "not-an-email",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 400)


    def test_user_can_register(self):
        data = {
            "username": "sania123",
            "email": "sania@example.com",
            "password": "StrongPass123!"
        }

        response = self.client.post(
            "/api/auth/register/",
            data,
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username="sania123")

        self.assertEqual(user.email, "sania@example.com")
        self.assertTrue(user.check_password("StrongPass123!"))
# Create your tests here.
