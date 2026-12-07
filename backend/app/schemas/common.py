from typing import Annotated

from pydantic import AfterValidator


def _validate_email_format(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or cleaned.startswith("@") or cleaned.endswith("@"):
        raise ValueError("Ingresá una dirección de correo válida.")
    local, domain = cleaned.split("@", 1)
    if not local or "." not in domain or domain.startswith(".") or domain.endswith(".") or " " in cleaned:
        raise ValueError("Ingresá una dirección de correo válida.")
    return cleaned


LocalEmail = Annotated[str, AfterValidator(_validate_email_format)]
