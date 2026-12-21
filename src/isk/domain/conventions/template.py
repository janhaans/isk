"""Sjabloontaal van de naamgevingsconventies (PRD §8.3.1).

Een sjabloon is tekst met placeholders tussen accolades, bijv. `{product_code}-web-{context}`.
Placeholdernamen zijn hoofdletterongevoelig. Uit een sjabloon kan een reguliere expressie met
benoemde groepen worden gemaakt om namen te ontleden (DR-007, DR-016, DR-021).
"""

import re
from collections.abc import Mapping

from isk.domain.codes import Hoofdletters
from isk.domain.errors import ConventionError

_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")
_PLACEHOLDER_NAME = re.compile(r"^[a-z_]+$")


def _check_braces(sjabloon: str) -> None:
    depth = 0
    for char in sjabloon:
        if char == "{":
            depth += 1
            if depth > 1:
                raise ConventionError(f"Geneste accolades in sjabloon '{sjabloon}'.")
        elif char == "}":
            depth -= 1
            if depth < 0:
                raise ConventionError(f"Accolades niet in balans in sjabloon '{sjabloon}'.")
    if depth != 0:
        raise ConventionError(f"Accolades niet in balans in sjabloon '{sjabloon}'.")


def placeholders(sjabloon: str) -> tuple[str, ...]:
    """Geef de placeholders van een sjabloon in volgorde, in kleine letters (FR-082).

    Args:
        sjabloon: Het sjabloon.

    Returns:
        De placeholdernamen in kleine letters, in volgorde van voorkomen (met herhalingen).

    Raises:
        ConventionError: bij ongebalanceerde of geneste accolades of een ongeldige naam.
    """
    _check_braces(sjabloon)
    names = tuple(match.strip().lower() for match in _PLACEHOLDER.findall(sjabloon))
    for name in names:
        if not _PLACEHOLDER_NAME.match(name):
            raise ConventionError(f"Ongeldige placeholder '{{{name}}}' in sjabloon '{sjabloon}'.")
    return names


def apply_case(text: str, hoofdletters: Hoofdletters) -> str:
    """AR-7: pas de hoofdletterinstelling van een conventie toe.

    Args:
        text: De tekst.
        hoofdletters: `lower`, `upper` of `ongewijzigd`.

    Returns:
        De tekst met de gevraagde hoofdletters.
    """
    if hoofdletters is Hoofdletters.LOWER:
        return text.lower()
    if hoofdletters is Hoofdletters.UPPER:
        return text.upper()
    return text


def fill(sjabloon: str, values: Mapping[str, str]) -> str:
    """Vul de placeholders van een sjabloon in (zonder hoofdletterinstelling).

    Args:
        sjabloon: Het sjabloon.
        values: Waarde per placeholdernaam (kleine letters).

    Returns:
        Het ingevulde sjabloon.

    Raises:
        ConventionError: als een placeholder geen waarde heeft.
    """
    placeholders(sjabloon)

    def replace(match: re.Match[str]) -> str:
        name = match.group(1).strip().lower()
        if name not in values:
            raise ConventionError(f"Geen waarde voor placeholder '{{{name}}}'.")
        return values[name]

    return _PLACEHOLDER.sub(replace, sjabloon)


def to_regex(
    sjabloon: str, patterns: Mapping[str, str], hoofdletters: Hoofdletters
) -> re.Pattern[str]:
    """Maak uit een sjabloon een reguliere expressie met een benoemde groep per placeholder.

    De vaste delen krijgen de hoofdletterinstelling van de conventie; een placeholder die
    meermaals voorkomt, moet telkens dezelfde waarde hebben.

    Args:
        sjabloon: Het sjabloon.
        patterns: Reguliere expressie per placeholdernaam.
        hoofdletters: Hoofdletterinstelling van de conventie.

    Returns:
        Een gecompileerde expressie die de hele tekst moet omvatten.

    Raises:
        ConventionError: als voor een placeholder geen patroon is opgegeven.
    """
    placeholders(sjabloon)
    parts: list[str] = []
    seen: set[str] = set()
    last = 0
    for match in _PLACEHOLDER.finditer(sjabloon):
        parts.append(re.escape(apply_case(sjabloon[last : match.start()], hoofdletters)))
        name = match.group(1).strip().lower()
        if name not in patterns:
            raise ConventionError(f"Geen patroon voor placeholder '{{{name}}}'.")
        parts.append(f"(?P={name})" if name in seen else f"(?P<{name}>{patterns[name]})")
        seen.add(name)
        last = match.end()
    parts.append(re.escape(apply_case(sjabloon[last:], hoofdletters)))
    return re.compile("^" + "".join(parts) + "$")
