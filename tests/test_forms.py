from __future__ import annotations

import unittest

from azov.web.forms import parse_application


class FormData(dict):
    def getlist(self, key: str) -> list[str]:
        value = self.get(key, [])
        return value if isinstance(value, list) else [value]


class ApplicationFormTests(unittest.TestCase):
    def valid_form(self) -> FormData:
        return FormData(
            nome="Operador",
            idade="21",
            experiencia="Jogo há alguns meses.",
            motivo="Quero participar da comunidade.",
            esquadrao="Assalto",
            mic="Sim",
            regras="1",
            disp=["Segunda|Noite", "Quarta|Tarde", "Segunda|Noite"],
        )

    def test_valid_form_is_normalized(self) -> None:
        data, error = parse_application(self.valid_form())
        self.assertIsNone(error)
        self.assertIsNotNone(data)
        self.assertEqual(data["disponibilidade"], "Segunda: noite\nQuarta: tarde")

    def test_invalid_age_is_rejected(self) -> None:
        form = self.valid_form()
        form["idade"] = "12"
        data, error = parse_application(form)
        self.assertIsNone(data)
        self.assertIn("idade válida", error)

    def test_non_ascii_digits_in_age_are_rejected(self) -> None:
        for bad_age in ("²", "٢١", "２１", "2 1", ""):
            form = self.valid_form()
            form["idade"] = bad_age
            data, error = parse_application(form)
            self.assertIsNone(data, bad_age)
            self.assertIn("idade", error)

    def test_missing_availability_is_rejected(self) -> None:
        form = self.valid_form()
        form["disp"] = []
        data, error = parse_application(form)
        self.assertIsNone(data)
        self.assertIn("disponibilidade", error)

    def test_invalid_squad_is_rejected(self) -> None:
        form = self.valid_form()
        form["esquadrao"] = "Comando"
        data, error = parse_application(form)
        self.assertIsNone(data)
        self.assertIn("esquadrão", error)


if __name__ == "__main__":
    unittest.main()
