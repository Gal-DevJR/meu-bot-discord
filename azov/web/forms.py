"""Validation and normalization for recruitment form submissions."""

from __future__ import annotations

from typing import Any

DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
TURNOS = ("Madrugada", "Manhã", "Tarde", "Noite")
ESQUADROES = ("Assalto", "Suporte", "Reconhecimento", "Blindados", "Aviação")


def clean_text(value: str | None, limit: int) -> str:
    text = "".join(char for char in (value or "") if char.isprintable() or char == "\n")
    return text.strip()[:limit]


def parse_application(form: Any) -> tuple[dict[str, str] | None, str | None]:
    """Validate submitted fields. Returns (data, error_message)."""
    name = clean_text(form.get("nome"), 50)
    age = clean_text(form.get("idade"), 3)
    experience = clean_text(form.get("experiencia"), 500)
    motivation = clean_text(form.get("motivo"), 800)
    squad = form.get("esquadrao")
    microphone = form.get("mic")

    if not (name and experience and motivation and form.get("regras")):
        return None, "Preencha todos os campos e aceite as regras."

    if not (age.isascii() and age.isdecimal()) or not 13 <= int(age) <= 99:
        return None, "Informe uma idade válida (a partir de 13 anos)."

    if squad not in ESQUADROES or microphone not in ("Sim", "Não"):
        return None, "Escolha o esquadrão e informe se tem microfone."

    selected: dict[str, set[str]] = {}
    for value in form.getlist("disp"):
        day, separator, shift = value.partition("|")
        if separator and day in DIAS and shift in TURNOS:
            selected.setdefault(day, set()).add(shift)

    if not selected:
        return None, "Marque ao menos um dia e turno de disponibilidade."

    availability = "\n".join(
        f"{day}: " + ", ".join(shift.lower() for shift in TURNOS if shift in selected[day])
        for day in DIAS
        if day in selected
    )

    return {
        "nome": name,
        "idade": age,
        "esquadrao": squad,
        "mic": microphone,
        "experiencia": experience,
        "motivo": motivation,
        "disponibilidade": availability,
    }, None
