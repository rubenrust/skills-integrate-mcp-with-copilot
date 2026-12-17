import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPBasicCredentials

from src.app import app, require_teacher


class TeacherAuthenticationTests(unittest.TestCase):
    def test_accepts_configured_teacher_credentials(self):
        with patch.dict(
            os.environ,
            {"TEACHER_USERNAME": "teacher", "TEACHER_PASSWORD": "correct horse"},
        ):
            result = require_teacher(
                HTTPBasicCredentials(
                    username="teacher",
                    password="correct horse",
                )
            )

        self.assertEqual(result, "teacher")

    def test_rejects_invalid_password(self):
        with patch.dict(
            os.environ,
            {"TEACHER_USERNAME": "teacher", "TEACHER_PASSWORD": "correct horse"},
        ):
            with self.assertRaises(HTTPException) as raised:
                require_teacher(
                    HTTPBasicCredentials(username="teacher", password="wrong")
                )

        self.assertEqual(raised.exception.status_code, 401)
        self.assertEqual(
            raised.exception.headers,
            {"WWW-Authenticate": "Basic"},
        )

    def test_fails_closed_when_credentials_are_not_configured(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(HTTPException) as raised:
                require_teacher(
                    HTTPBasicCredentials(username="teacher", password="password")
                )

        self.assertEqual(raised.exception.status_code, 503)

    def test_signup_and_unregister_require_teacher_authentication(self):
        for path, method in (
            ("/activities/{activity_name}/signup", "POST"),
            ("/activities/{activity_name}/unregister", "DELETE"),
        ):
            route = next(
                route
                for route in app.routes
                if getattr(route, "path", None) == path
                and method in getattr(route, "methods", set())
            )
            dependencies = route.dependant.dependencies

            self.assertTrue(
                any(dependency.call is require_teacher for dependency in dependencies),
                f"{method} {path} must require teacher authentication",
            )


if __name__ == "__main__":
    unittest.main()
