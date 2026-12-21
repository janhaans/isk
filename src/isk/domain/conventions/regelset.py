"""Regelset van een product: de vastgelegde versies van alle NC's en KT's (FR-085)."""

from collections.abc import Mapping
from dataclasses import dataclass

from isk.domain.codes import Omgeving, RegelCode
from isk.domain.conventions.convention import Convention
from isk.domain.conventions.server_name import ServerNameRule
from isk.domain.errors import ConventionError


@dataclass(frozen=True)
class Koppeltabel:
    """Versie van een naamgevende koppeltabel met één sleutel (KT-01, KT-02, KT-04).

    Attributes:
        code: Code van de koppeltabel.
        versie: Versienummer.
        waarden: Waarde per sleutel (kavelcode of contextcode).
    """

    code: RegelCode
    versie: int
    waarden: Mapping[str, str]


@dataclass(frozen=True)
class DomeinTabel:
    """KT-03: domeingroep + omgeving → domein (FQDN).

    Attributes:
        code: Altijd KT-03.
        versie: Versienummer.
        waarden: Domein per (domeingroep, omgeving).
    """

    code: RegelCode
    versie: int
    waarden: Mapping[tuple[str, Omgeving], str]


@dataclass(frozen=True)
class Regelset:
    """De regelset van een product: NC-01 t/m NC-09 en KT-01 t/m KT-04.

    Attributes:
        server_naam: NC-01 (conventie plus validatieregel).
        conventies: NC-02 t/m NC-09.
        kavel_letters: KT-01.
        domeingroepen: KT-02.
        domeinen: KT-03.
        endpoint_segmenten: KT-04.
    """

    server_naam: ServerNameRule
    conventies: Mapping[RegelCode, Convention]
    kavel_letters: Koppeltabel
    domeingroepen: Koppeltabel
    domeinen: DomeinTabel
    endpoint_segmenten: Koppeltabel

    def convention(self, code: RegelCode) -> Convention:
        """Geef een conventie uit de regelset.

        Args:
            code: NC-02 t/m NC-09.

        Returns:
            De conventie.

        Raises:
            ConventionError: als de conventie niet in de regelset staat.
        """
        try:
            return self.conventies[code]
        except KeyError:
            raise ConventionError(f"Conventie {code} ontbreekt in de regelset.") from None

    def versies(self) -> dict[RegelCode, int]:
        """Geef per NC en KT het versienummer (voor snapshot en bijlage, §10.1).

        Returns:
            Versienummer per regelcode.
        """
        versies = {code: conv.versie for code, conv in self.conventies.items()}
        versies[RegelCode.NC_01] = self.server_naam.convention.versie
        for tabel in (self.kavel_letters, self.domeingroepen, self.endpoint_segmenten):
            versies[tabel.code] = tabel.versie
        versies[self.domeinen.code] = self.domeinen.versie
        return dict(sorted(versies.items()))
