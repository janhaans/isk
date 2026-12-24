"""Conventies met varianten, omgevingswaarden en hoofdletterinstelling (FR-081, §8.3.1)."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from isk.domain.codes import DatabaseRol, Hoofdletters, Omgeving, RegelCode
from isk.domain.conventions.template import apply_case, fill, placeholders


@dataclass(frozen=True)
class Variant:
    """Eén variant van een conventie.

    Attributes:
        sjabloon: Het sjabloon met placeholders.
        omgevingen: Omgevingen waarvoor de variant geldt; None = alle (en "zonder omgeving").
        context: Contextcode waarvoor de variant geldt; None = alle contexten.
        suffix: True = alleen met suffix, False = alleen zonder; None = beide.
        database_rol: Database_rol waarvoor de variant geldt; None = alle rollen (NC-05).
    """

    sjabloon: str
    omgevingen: frozenset[Omgeving] | None = None
    context: str | None = None
    suffix: bool | None = None
    database_rol: DatabaseRol | None = None

    def matches(
        self,
        omgeving: Omgeving | None,
        context: str | None,
        met_suffix: bool | None,
        database_rol: DatabaseRol | None = None,
    ) -> bool:
        """Geef aan of de variant past bij omgeving, context, suffix en Database_rol.

        Args:
            omgeving: Omgeving van het object, of None als de naam niet per omgeving is.
            context: Contextcode, of None.
            met_suffix: Of er een suffix is; None als de conventie geen suffix kent.
            database_rol: De Database_rol, of None.

        Returns:
            True als de variant van toepassing is.
        """
        if self.omgevingen is not None and omgeving not in self.omgevingen:
            return False
        if self.context is not None and self.context != context:
            return False
        if self.database_rol is not None and self.database_rol != database_rol:
            return False
        return self.suffix is None or self.suffix == met_suffix

    @property
    def specificity(self) -> int:
        """§8.3.1: context of Database_rol gaat voor omgeving, omgeving gaat voor algemeen."""
        eigen = self.context is not None or self.database_rol is not None
        return (2 if eigen else 0) + (1 if self.omgevingen is not None else 0)


@dataclass(frozen=True)
class Convention:
    """Een versie van een naamgevingsconventie (NC-01 t/m NC-09).

    Attributes:
        code: Code van de conventie.
        versie: Versienummer (1, 2, ...).
        hoofdletters: Hoofdletterinstelling van het resultaat (AR-7).
        varianten: De varianten.
        omgevingswaarden: Wat `{omgeving}` per omgeving oplevert.
        tierwaarden: Wat `{tier}` per Tier-code oplevert.
    """

    code: RegelCode
    versie: int
    hoofdletters: Hoofdletters
    varianten: tuple[Variant, ...]
    omgevingswaarden: Mapping[Omgeving, str] = field(default_factory=dict)
    tierwaarden: Mapping[str, str] = field(default_factory=dict)

    def select(
        self,
        omgeving: Omgeving | None = None,
        context: str | None = None,
        met_suffix: bool | None = None,
        database_rol: DatabaseRol | None = None,
    ) -> Variant | None:
        """Kies de meest specifieke passende variant (context of rol > omgeving > algemeen).

        Args:
            omgeving: Omgeving van het object, of None.
            context: Contextcode, of None.
            met_suffix: Of er een suffix is, of None.
            database_rol: De Database_rol, of None.

        Returns:
            De variant, of None als geen variant past. Bij gelijke specificiteit wint de eerste.
        """
        passend = [
            v for v in self.varianten if v.matches(omgeving, context, met_suffix, database_rol)
        ]
        if not passend:
            return None
        return max(passend, key=lambda v: v.specificity)

    def render(  # noqa: PLR0913 - elk gegeven stuurt de variantkeuze (§8.3.1).
        self,
        values: Mapping[str, str],
        *,
        omgeving: Omgeving | None = None,
        tier: str | None = None,
        context: str | None = None,
        met_suffix: bool | None = None,
        database_rol: DatabaseRol | None = None,
    ) -> str | None:
        """Vul de passende variant in en pas de hoofdletterinstelling toe.

        Args:
            values: Waarden voor de overige placeholders (bijv. `product_code`, `domein`).
            omgeving: Omgeving; levert `{omgeving}` via de omgevingswaarden.
            tier: Tier-code; levert `{tier}` via de tierwaarden.
            context: Contextcode voor de variantkeuze.
            met_suffix: Of er een suffix is, voor de variantkeuze.
            database_rol: De Database_rol, voor de variantkeuze.

        Returns:
            De naam, of None als geen variant of omgevings-/tierwaarde van toepassing is.

        Raises:
            ConventionError: als een placeholder van de variant geen waarde heeft.
        """
        variant = self.select(omgeving, context, met_suffix, database_rol)
        if variant is None:
            return None
        alle = dict(values)
        names = set(placeholders(variant.sjabloon))
        if "omgeving" in names:
            if omgeving is None or omgeving not in self.omgevingswaarden:
                return None
            alle["omgeving"] = self.omgevingswaarden[omgeving]
        if "tier" in names:
            if tier is None or tier not in self.tierwaarden:
                return None
            alle["tier"] = self.tierwaarden[tier]
        return apply_case(fill(variant.sjabloon, alle), self.hoofdletters)

    def omgeving_for_value(self, waarde: str) -> Omgeving | None:
        """Zoek de omgeving bij een omgevingswaarde (omgekeerde omgevingswaarden-tabel).

        Args:
            waarde: Bijv. `ACC` of `productie`.

        Returns:
            De omgeving, of None als de waarde onbekend is.
        """
        for omgeving, value in self.omgevingswaarden.items():
            if value == waarde:
                return omgeving
        return None
