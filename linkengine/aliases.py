"""
Legislative aliases — codes, consolidated texts (testi unici) and EU/international acts.

**One record per alias.** Each alias is a single :class:`Alias` in the ordered ``ALIASES``
registry, carrying everything that defines it:

* ``patterns`` — how it is *recognized* in text (full names + abbreviations, e.g. ``c.c.``
  ``c.p.c.`` ``TUIR`` ``T.U.B.`` ``l. fall.``); empty for acts present in the alias
  table but not yet recognized from free text;
* ``nir`` — its ``urn:nir`` *act base* (``authority:doctype:date;number[:annex]``) for national
  acts (the standard ``urn:nir`` base for each code). The date is kept full (YYYY-MM-DD);
  the URN layer trims it to the year;
* ``celex`` — its CELEX id for EU acts that are a single regulation/treaty/charter;
* ``display`` — its human name for ``urn_to_text``;
* ``scope`` — ``"national"`` / ``"eu"`` / ``"intl"``;
* ``via_decree`` — the text is an annex of the decree that approves it and is also cited
  through that decree's number (``art. 216 r.d. 267/1942`` is ``art. 216 l. fall.``): the
  decree form then resolves to the same identifier as the alias form.

An alias is a reference on its own only under its exact ``display`` name; an abbreviation
(``c.c.``, ``L.F.``) needs a partition (``art. 2697 c.c.``), so a bare ``L.F.`` such as a
party's initials is not read as a citation (see ``assembler._valid``).

To add or edit an alias, change its one record here — the per-field maps consumed elsewhere
(``ALIAS_NIR`` / ``ALIAS_DISPLAY`` / ``ALIAS_CELEX`` / ``EU_ALIASES`` / ``INTL_ALIASES`` /
``ALIAS_PATTERNS``) are *derived* from ``ALIASES`` at import time.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .model import Entity, Span
from .normalize import partition_to_locator

I = re.IGNORECASE


@dataclass(frozen=True)
class Alias:
    """A single legislative alias and everything that defines it (recognition + nir/celex +
    display + scope). See the module docstring."""
    code: str
    scope: str = "national"                       # "national" | "eu" | "intl"
    patterns: Tuple[str, ...] = field(default_factory=tuple)   # regex recognized in text
    nir: str = ""                                 # urn:nir act base (national)
    celex: str = ""                               # CELEX id (eu single act)
    display: str = ""                             # human name for urn_to_text
    via_decree: bool = False                      # also cited as "art. N <decree number>" (see above)


# ── The registry — one record per alias, recognition order preserved ────────────
# Order matters only for readability: recognition collects *all* matches and resolves overlaps
# by length (see recognizers._nonoverlap), so a longer name always wins over a shorter one
# regardless of position. The grouping (disposizioni d'attuazione, then codici, then testi
# unici, then EU acts) mirrors how a reader scans the text.
def _statuto(name: str) -> str:
    """"Statuto [speciale] [della|del|per la|per il] [Regione [autonoma]] <name>"."""
    return (r"statuto(?:\s+speciale)?(?:\s+(?:della|del|dello|per\s+la|per\s+il|per\s+l['’]\s?))?"
            r"(?:\s+regione(?:\s+autonoma)?(?:\s+(?:della|del))?)?\s+(?:" + name + r")\b")


ALIASES: List[Alias] = [
    # — disposizioni di attuazione (before the plain codes) —
    Alias("DISP_ATT_COD_PROC_CIV", nir="stato:regio.decreto:1941-08-25;1368:1",
          patterns=(r"disp(?:osizioni)?\.?\s+(?:di\s+)?att(?:uazione)?\.?\s+(?:del\s+)?c\.?\s?p\.?\s?c\.?",)),
    Alias("DISP_ATT_COD_PROC_PEN", nir="stato:decreto.legislativo:1989-07-28;271:1",
          patterns=(r"disp(?:osizioni)?\.?\s+(?:di\s+)?att(?:uazione)?\.?\s+(?:del\s+)?c\.?\s?p\.?\s?p\.?",)),
    Alias("DISP_ATT_COD_CIV", nir="stato:regio.decreto:1942-03-30;318:1",
          patterns=(r"disp(?:osizioni)?\.?\s+(?:di\s+)?att(?:uazione)?\.?\s+(?:del\s+)?c\.?\s?c\.?",)),

    # — codici militari & processo amministrativo (before the plain codice penale / c.p.) —
    Alias("COD_MIL_PACE", nir="stato:relazione.e.regio.decreto:1941-02-20;303:1",
          patterns=(r"cod(?:ice)?\.?\s+pen(?:ale)?\.?\s+mil(?:itare)?\.?\s+(?:di\s+)?pace|\bc\.?p\.?m\.?p\.?\b",)),
    Alias("COD_MIL_GUERRA", nir="stato:relazione.e.regio.decreto:1941-02-20;303:1",
          patterns=(r"cod(?:ice)?\.?\s+pen(?:ale)?\.?\s+mil(?:itare)?\.?\s+(?:di\s+)?guerra|\bc\.?p\.?m\.?g\.?\b",)),
    Alias("COD_PROCESSO_AMM", nir="stato:decreto.legislativo:2010-07-02;104:2",
          display="codice del processo amministrativo",
          patterns=(r"codice\s+(?:del\s+)?processo\s+amministrativo|cod\.?\s*proc\.?\s*amm\.?|\bc\.?\s?p\.?\s?a\.?\b",)),

    # — codici (procedura before the plain code). "cod.proc.civ." allows no spaces between
    #   segments (the dots separate them), so the attached form parses too. —
    Alias("COD_PROC_CIV", nir="stato:regio.decreto:1940-10-28;1443:1",
          display="codice di procedura civile",
          patterns=(r"codice\s+(?:di\s+)?procedura\s+civile|cod\.?\s*proc\.?\s*civ\.?|\bc\.?\s?p\.?\s?c\.?\b",)),
    Alias("COD_PROC_PEN", nir="presidente.repubblica:decreto:1988-09-22;447",
          display="codice di procedura penale",
          patterns=(r"codice\s+(?:di\s+)?procedura\s+penale|cod\.?\s*proc\.?\s*pen\.?|\bc\.?\s?p\.?\s?p\.?\b",)),
    # — preleggi ("Disposizioni sulla legge in generale", premised to the codice civile).
    #   Same R.D. 262/1942 as the codice civile but a different annex: preleggi are part :1,
    #   the codice civile is part :2 — citing one as the other is a wrong reference. —
    Alias("PRELEGGI", nir="stato:regio.decreto:1942-03-16;262:1", display="preleggi",
          patterns=(r"\bpreleggi\b",
                    r"disposizioni\s+preliminari\s+(?:al|del)\s+codice\s+civile",
                    r"disposizioni\s+sulla\s+legge\s+in\s+generale",
                    r"disp\.?\s*prel\.?\s*(?:al\s+)?c\.?\s?c\.?")),
    Alias("COD_CIV", nir="stato:regio.decreto:1942-03-16;262:2", display="codice civile",
          patterns=(r"codice\s+civile|cod\.?\s*civ\.?|\bc\.?\s?c\.?\b(?!\.?\s*n\.?\s*l)",)),
    Alias("COD_PEN", nir="stato:regio.decreto:1930-10-19;1398:1", display="codice penale",
          patterns=(r"codice\s+penale|cod\.?\s*pen\.?|\bc\.?\s?p\.?\b",)),
    Alias("COD_STRADA", nir="stato:decreto.legislativo:1992-04-30;285", display="codice della strada",
          patterns=(r"codice\s+della\s+strada|cod\.?\s*strada|\bc\.?\s?d\.?\s?s\.?\b",)),
    Alias("COD_CONSUMO", nir="stato:decreto.legislativo:2005-09-06;206", display="codice del consumo",
          patterns=(r"codice\s+del\s+consumo",)),
    # — codice deontologico forense (CNF professional-conduct code): recognized as an alias,
    #   but it is not a state act, so no identifier is derivable (nir/celex empty ⇒ urn "") —
    Alias("COD_DEONT_FORENSE", display="codice deontologico forense",
          patterns=(r"codice\s+deontologico\s+forense",)),
    Alias("COD_CONTR_PUBBL", nir="stato:decreto.legislativo:2016-04-18;50",
          display="codice dei contratti pubblici",
          patterns=(r"codice\s+dei\s+contratti\s+pubblici|codice\s+degli\s+appalti",)),
    Alias("COD_AMM_DIGIT", nir="stato:decreto.legislativo:2005-03-07;82",
          patterns=(r"codice\s+dell['’]?\s?amministrazione\s+digitale|\bc\.?\s?a\.?\s?d\.?\b",)),
    Alias("COD_PROT_DATI", nir="stato:decreto.legislativo:2003-06-30;196",
          patterns=(r"codice\s+(?:della\s+privacy|in\s+materia\s+di\s+protezione\s+dei\s+dati)",)),
    Alias("COD_CRISI_IMPRESA", nir="stato:decreto.legislativo:2019-01-12;14",
          patterns=(r"codice\s+della\s+crisi(?:\s+d['’]impresa)?",)),
    Alias("COD_PROPR_INDUSTRIALE", nir="stato:decreto.legislativo:2005-02-10;30",
          patterns=(r"codice\s+della\s+propriet[aà]\s+industriale",)),
    Alias("COD_NAVIG", nir="stato:regio.decreto:1942-03-30;327:1", display="codice della navigazione",
          patterns=(r"codice\s+(?:della\s+)?navigazione|cod\.?\s*nav\.?|\bc\.?\s?nav\.?\b",)),
    Alias("COD_ASSICURAZIONI_PRIV", nir="stato:decreto.legislativo:2005-09-07;209",
          patterns=(r"codice\s+delle\s+assicurazioni(?:\s+private)?",)),
    Alias("COD_BENI_CULT", nir="stato:decreto.legislativo:2004-01-22;42", display="codice dei beni culturali",
          patterns=(r"codice\s+dei\s+beni\s+culturali",)),

    # — legge fallimentare (annex 1 of R.D. 267/1942), statuti, ordinamento penitenziario.
    #   Full name, "l. fall." / "legge fall." / "legge fallim.", and the initials "L.F." / "LF";
    #   the period of an abbreviation belongs to it, the one closing the sentence after
    #   "legge fallimentare" does not. —
    Alias("LEGGE_FALL", nir="stato:regio.decreto:1942-03-16;267:1", display="legge fallimentare",
          via_decree=True,
          patterns=(r"\bl(?:egge)?\.?\s*(?:fallimentare|fall(?:im)?\b\.?)|\bl\.?\s?f\.?\b",)),
    Alias("STATUTO_LAVORATORI", nir="stato:legge:1970-05-20;300", display="Statuto dei lavoratori",
          patterns=(r"statuto\s+dei\s+lavoratori",)),
    # "statuto del contribuente" = legge 212/2000. Matches "del contribuente" / "dei diritti del/dei
    # contribuente/i" / bare "contribuente".
    Alias("STATUTO_CONTRIB", nir="stato:legge:2000-07-27;212", display="Statuto del contribuente",
          patterns=(r"statuto\s+(?:del\s+|dei\s+diritti\s+de[il]\s+)?contribuent[ei]",)),
    # Statuti delle regioni a autonomia speciale, approvati con legge costituzionale. The
    # article and "Regione" are optional: "Statuto speciale per la Sardegna", "Statuto speciale
    # Trentino-Alto Adige", "Statuto della Regione siciliana" are all cited.
    Alias("STATUTO_REG_SICILIA", nir="stato:legge.costituzionale:1948-02-26;2",
          display="Statuto della Regione Siciliana",
          patterns=(_statuto(r"sicilia|siciliana"),)),
    Alias("STATUTO_REG_SARDEGNA", nir="stato:legge.costituzionale:1948-02-26;3",
          display="Statuto speciale della Sardegna",
          patterns=(_statuto(r"sardegna|sarda"),)),
    Alias("STATUTO_REG_VALLE_AOSTA", nir="stato:legge.costituzionale:1948-02-26;4",
          display="Statuto speciale della Valle d'Aosta",
          patterns=(_statuto(r"valle\s+d['’]\s*aosta"),)),
    Alias("STATUTO_REG_TRENTINO_ALTO_ADIGE",
          nir="stato:legge.costituzionale:1948-02-26;5",
          display="Statuto speciale del Trentino-Alto Adige",
          patterns=(_statuto(r"trentino[\s-]+alto\s+adige"),)),
    Alias("STATUTO_REG_FRIULI_VENEZIA_GIULIA",
          nir="stato:legge.costituzionale:1963-01-31;1",
          display="Statuto speciale del Friuli-Venezia Giulia",
          patterns=(_statuto(r"friuli[\s-]+venezia\s+giulia"),)),
    Alias("ORDIN_PENIT", nir="stato:legge:1975-07-26;354", display="ordinamento penitenziario",
          patterns=(r"ordinamento\s+penitenziario",)),

    # — testi unici (recognized) —
    Alias("TU_IMPOSTE_REDDITO", nir="presidente.repubblica:decreto:1986-12-22;917", display="TUIR",
          patterns=(r"testo\s+unico\s+(?:delle\s+)?imposte\s+sui\s+redditi"
                    r"|\bt\.?\s?u\.?\s+(?:delle\s+)?imposte\s+sui\s+redditi|\bt\.?u\.?i\.?r\.?\b",)),
    Alias("TU_BANCARIO", nir="stato:decreto.legislativo:1993-09-01;385", display="TUB",
          patterns=(r"testo\s+unico\s+bancario|\bt\.?u\.?b\.?\b",)),
    Alias("TU_FINANZE", nir="stato:decreto.legislativo:1998;58", display="TUF",
          patterns=(r"testo\s+unico\s+(?:della\s+|dell['’]?\s?intermediazione\s+)?finanz(?:a|iaria)"
                    r"|\bt\.?u\.?f\.?\b",)),
    Alias("TU_ENTI_LOCALI", nir="stato:decreto.legislativo:2000-08-18;267", display="TUEL",
          patterns=(r"testo\s+unico\s+(?:degli\s+)?enti\s+locali|\bt\.?u\.?e\.?l\.?\b",)),
    Alias("TU_EDILIZIA", nir="presidente.repubblica:decreto:2001-06-06;380", display="Testo Unico Edilizia",
          patterns=(r"testo\s+unico\s+(?:dell['’]?\s?)?edilizia",)),
    Alias("TU_IMMIGRAZIONE", nir="stato:decreto.legislativo:1998-07-25;286", display="Testo Unico Immigrazione",
          patterns=(r"testo\s+unico\s+(?:sull['’]?\s?)?immigrazione",)),
    Alias("TU_IMPOSTA_REGISTRO", nir="presidente.repubblica:decreto:1986-04-26;131",
          display="Testo Unico del Registro",
          patterns=(r"testo\s+unico\s+(?:(?:dell['’]?\s?imposta\s+di|del)\s+)?registro"
                    r"|\bt\.?\s?u\.?\s+(?:dell['’]?\s?imposta\s+di\s+)?registro\b|\bt\.?u\.?r\.?\b",)),
    Alias("TU_DOGANALE", nir="presidente.repubblica:decreto:1973-01-23;43", display="TULD",
          patterns=(r"testo\s+unico\s+(?:dell[ae]\s+)?legg[ei]\s+doganal[ei]|\bt\.?u\.?l\.?d\.?\b",)),
    # testo unico successioni e donazioni = d.lgs. 31 ottobre 1990, n. 346
    Alias("TU_SUCCESSIONI", nir="stato:decreto.legislativo:1990-10-31;346",
          display="Testo Unico Successioni",
          patterns=(r"(?:testo\s+unico|\bt\.?\s?u\.?)\s+(?:delle\s+)?successioni(?:\s+e\s+donazioni)?",
                    r"\bt\.?u\.?s\.?\b",
                    r"imposta\s+sull[e'’]\s?successioni\s+e\s+donazioni")),
    Alias("TU_AMBIENTE", nir="stato:decreto.legislativo:2006-04-03;152", display="codice dell'ambiente",
          patterns=(r"testo\s+unico\s+ambiental[ei]|codice\s+dell['’]?\s?ambiente|\bt\.?\s?u\.?\s?a\.?\b",)),
    Alias("TU_ACCISE", nir="stato:decreto.legislativo:1995-10-26;504", display="Testo Unico Accise",
          patterns=(r"testo\s+unico\s+(?:delle\s+)?accise",)),
    Alias("TU_STUPEFACENTI", nir="presidente.repubblica:decreto:1990-10-09;309",
          patterns=(r"testo\s+unico\s+(?:degli\s+)?stupefacenti",)),
    Alias("TU_PUBBL_SICUREZZA", nir="stato:regio.decreto:1931-06-18;773:1",
          patterns=(r"\bt\.?u\.?l\.?p\.?s\.?\b",)),

    # — Costituzione. The proper noun is "Cost." or capitalized "Costituzione"; the lowercase
    #   common noun ("costituzione in giudizio", "...di parte civile", "...di società") is NOT
    #   the Constitution — match only the abbreviation or a capital-C full word. —
    #   Normattiva resolves the Constitution without a date: urn:nir:stato:costituzione~art23
    Alias("COST", nir="stato:costituzione", display="Costituzione",
          patterns=(r"(?-i:Costituzione)|\bcost\.",)),

    # — testi unici / codici present in the alias table but not recognized from free text —
    Alias("COD_COM_ELETTR", nir="stato:decreto.legislativo:2003-08-01;259"),
    Alias("COD_NAUTICA_DIPORTO", nir="stato:decreto.legislativo:2005-07-18;171"),
    Alias("COD_ORDINAM_MIL", nir="stato:decreto.legislativo:2010-03-15;66"),
    Alias("COD_PARI_OPPOR", nir="stato:decreto.legislativo:2006-04-11;198"),
    Alias("COD_PROC_PEN_1930", nir="stato:regio.decreto:1930-10-19;1399",
          display="codice di procedura penale 1930",
          patterns=(r"codice\s+di\s+procedura\s+penale\s+1930\b",)),
    Alias("TU_ACQUE", nir="stato:regio.decreto:1933-12-11;1775:1"),
    Alias("TU_AVVOCATURA_STATO", nir="stato:regio.decreto:1933-10-30;1612:1"),
    Alias("TU_CASELLARIO_GIUDIZ", nir="presidente.repubblica:decreto:2002-11-14;313"),
    Alias("TU_CIRCOLAZ_EU", nir="presidente.repubblica:decreto:2002-01-18;54"),
    Alias("TU_CORTE_CONTI", nir="stato:regio.decreto:1934-07-12;1214:1"),
    Alias("TU_DEBITO_PUBBL", nir="presidente.repubblica:decreto:2003-12-30;398"),
    Alias("TU_DOCUMENTAZIONE_AMM", nir="presidente.repubblica:decreto:2000-12-28;445"),
    Alias("TU_ELEZIONE", nir="presidente.repubblica:decreto:1960-05-16;570:1"),
    Alias("TU_ESPROPRIAZIONE_PUBBL", nir="presidente.repubblica:decreto:2001-06-08;327"),
    Alias("TU_IMPIEGATI", nir="presidente.repubblica:decreto:1957-03-30;3"),
    Alias("TU_LEGGI_CONS_STATO", nir="stato:regio.decreto:1924-06-26;1054:1"),
    Alias("TU_LEGGI_SANITARIE", nir="stato:regio.decreto:1934-07-27;1265:1"),
    Alias("TU_ORDINAM_MIL", nir="presidente.repubblica:decreto:2010-03-15;90"),
    Alias("TU_PESCA", nir="stato:regio.decreto:1931-10-08;1604:1"),
    Alias("TU_PUBBL_IMPIEGO", nir="stato:decreto.legislativo:2001-03-30;165"),
    Alias("TU_SEQUESTRO", nir="presidente.repubblica:decreto:1950-01-05;180:1"),
    Alias("TU_SOCIETA_PART_PUBBL", nir="stato:decreto.legislativo:2016-08-19;175"),
    Alias("TU_SPESE_GIUST", nir="presidente.repubblica:decreto:2002-05-30;115"),
    Alias("REG_COD_NAVIG", nir="presidente.repubblica:decreto:1952-02-15;328:1"),

    # — EU treaties / charters / regulations (scope "eu"; CELEX-backed) —
    Alias("TRATTATO_FUNZ_UE", "eu", celex="CELEX:12012E/TXT",          # TFUE (consolidato 2012)
          patterns=(r"trattato\s+sul\s+funzionamento\s+dell['’]?\s?unione\s+europea|\bt\.?f\.?u\.?e\.?\b",)),
    Alias("TRATTATO_UE", "eu", celex="CELEX:12016ME/TXT",             # TUE (consolidato 2016)
          patterns=(r"trattato\s+sull['’]?\s?unione\s+europea|\bt\.?u\.?e\.?\b",)),
    Alias("TRATTATO_CECA", "eu", celex="CELEX:11951K",                # trattato CECA (Parigi 1951)
          display="Trattato CECA",
          patterns=(r"trattato\s+c\.?e\.?c\.?a\.?\b",)),
    # trattato CEE (Roma 1957) before CE (Maastricht) so "CEE" is not read as "CE".
    Alias("TRATTATO_CEE", "eu", celex="CELEX:11957E/TXT",             # trattato CEE (Roma 1957)
          patterns=(r"trattato\s+(?:c\.?e\.?e\.?|che\s+istituisce\s+la\s+comunit[aà]\s+economica\s+europea)\b",
                    # "Trattato di Roma" and "Trattato istitutivo della CEE"
                    r"trattato\s+di\s+roma\b",
                    r"trattato\s+istitutivo\s+(?:della\s+|dell['’]\s?)?(?:c\.?e\.?e\.?\b|"
                    r"comunit[aà]\s+economica\s+europea\b)")),
    Alias("TRATTATO_CE", "eu", celex="CELEX:12002E/TXT",              # trattato CE (Maastricht, cons. 2002)
          patterns=(r"trattato\s+(?:c\.?e\.?|che\s+istituisce\s+la\s+comunit[aà]\s+europea)\b",
                    r"trattato\s+istitutivo\s+(?:della\s+)?(?:c\.?e\.?\b|comunit[aà]\s+europea\b)")),
    Alias("CARTA_DIR_FOND_UE", "eu", celex="CELEX:12012P/TXT",        # Carta dei diritti fondamentali UE
          patterns=(r"carta\s+dei\s+diritti\s+fondamentali|\bc\.?d\.?f\.?u\.?e\.?\b",)),
    Alias("GDPR", "eu", celex="CELEX:32016R0679",                    # reg. (UE) 2016/679
          patterns=(r"\b(?:gdpr|rgpd)\b",)),
    Alias("COD_DOGANALE_COMUN", "eu", celex="CELEX:31992R2913",       # codice doganale comunitario (CEE 2913/92)
          patterns=(r"codice\s+doganale\s+comunitario|\bc\.?d\.?c\.?\b",)),
    Alias("COD_DOGANALE_UNIONE", "eu", celex="CELEX:32013R0952",      # codice doganale dell'Unione (UE 952/2013)
          patterns=(r"codice\s+doganale\s+dell['’]?\s?unione(?:\s+europea)?|\bc\.?d\.?u\.?\b",)),
    # Convenzione di Bruxelles 1968 (giurisdizione ed esecuzione, versione consolidata 1998).
    Alias("CONV_BRUXELLES", "eu", celex="CELEX:41998A0126", display="Convenzione di Bruxelles",
          patterns=(r"convenzione\s+di\s+bruxelles",)),

    # — special: the URN is a literal token coinciding with the alias (no nir/celex) —
    # CEDU (international) and the EU Common Customs Tariff (comunitario; its "voci"/"capitoli"
    # are not URN-able, so the URN is just the alias token).
    # "CEDU" followed by a pronouncement ("CEDU, sentenza …") is the Strasbourg *court*
    # (recognizers._COURT_PATTERNS), not the convention — hence the negative lookahead.
    # Require the Convention name. A bare "Protocollo n. 1" could belong to another treaty.
    *[Alias(f"CONV_EU_DIR_UOMO_P{n}", "intl", display=f"Protocollo n. {n} alla CEDU",
            patterns=(rf"\bprot(?:ocollo|\.)\s*(?:n[.°º]?\s*)?{n}\s+(?:alla\s+)?c\.?e\.?d\.?u\.?\b",))
      for n in range(1, 17)],
    Alias("CONV_EU_DIR_UOMO", "intl", display="CEDU",
          patterns=(r"convenzione\s+europea\s+dei\s+diritti\s+dell['’]?\s?uomo"
                    # the official title; "Protocollo ... alla Convenzione per la salvaguardia"
                    # is a protocol, whose articles are not the Convention's
                    r"|(?<!alla\s)convenzione\s+(?:europea\s+)?per\s+la\s+salvaguardia\s+dei\s+diritti\s+"
                    r"dell['’]?\s?uomo(?:\s+e\s+delle\s+libert[aà]\s+fondamentali)?"
                    r"|convenzione\s+e\.?d\.?u\.?\b"
                    r"|\bc\.?e\.?d\.?u\.?\b(?!\s*,?\s*(?:sentenz|ordinanz|decision|sent\.|ord\.))",)),
    Alias("TARIFFA_DOGANALE_COM", "eu", display="tariffa doganale comune",
          patterns=(r"tariffa\s+doganale\s+comune",)),
    # Combined Nomenclature (Annex I of reg. CEE 2658/87, republished yearly): cited by
    # voci/note/sezioni/capitoli, none of which is a URN-able locator — the URN is the bare
    # alias token, always without partitions.
    Alias("NOMENCLATURA_COMBINATA", "eu", display="nomenclatura combinata",
          patterns=(r"nomenclatura\s+combinata",)),
]

# These aliases already accepted all their named variants standalone before the registry was
# derived. Keep that established behavior; newly admitted aliases use the stricter exact-display
# rule in the assembler.
VARIANT_SELF_VALID_ALIASES = frozenset({
    "STATUTO_CONTRIB",
    "STATUTO_REG_SICILIA",
    "STATUTO_REG_SARDEGNA",
    "STATUTO_REG_VALLE_AOSTA",
    "STATUTO_REG_TRENTINO_ALTO_ADIGE",
    "STATUTO_REG_FRIULI_VENEZIA_GIULIA",
    "TARIFFA_DOGANALE_COM",
    "NOMENCLATURA_COMBINATA",
})

# A name emitted by ``urn_to_text`` must also be a complete reference when read back. Derive
# the additional set from displayable, recognizable aliases with one unambiguous identifier.
_ALIAS_IDENTIFIER_COUNTS = Counter(a.nir or a.celex for a in ALIASES if a.nir or a.celex)
SELF_VALID_ALIASES = VARIANT_SELF_VALID_ALIASES | frozenset(
    a.code for a in ALIASES
    if a.patterns and a.display and (a.nir or a.celex)
    and _ALIAS_IDENTIFIER_COUNTS[a.nir or a.celex] == 1
)


# ── Derived per-field maps (consumed elsewhere; do not edit — edit ALIASES above) ──
ALIAS_NIR = {a.code: a.nir for a in ALIASES if a.nir}
ALIAS_DISPLAY = {a.code: a.display for a in ALIASES if a.display}
ALIAS_CELEX = {a.code: a.celex for a in ALIASES if a.celex}
EU_ALIASES = frozenset(a.code for a in ALIASES if a.scope == "eu")
INTL_ALIASES = frozenset(a.code for a in ALIASES if a.scope == "intl")
ALIAS_PATTERNS = [(p, a.code) for a in ALIASES for p in a.patterns]

_ALIAS_COMPILED = [(re.compile(p, I), v) for p, v in ALIAS_PATTERNS]

# Bare "CE" / "TCE" as the EC Treaty ("art. 87 CE", "artt. 56 CE e 58 CE", "art. 234 TCE"),
# only after an article within the treaty's actual range. Uppercase-only ("(?-i:...)") keeps
# out the clitic pronoun "ce" and OCR damage where "c.c." becomes "ce" ("art. 2303 ce"); the
# upper bound on the article number is a second, independent guard. The gap between article
# number and the acronym excludes sentence punctuation but admits partition abbreviations
# ("art. 88, n. 3, CE"; "art. 4, lett. b), CE") — and must never cross a doctype word:
# in "art. 78 Regolamento CE 2913/1992" the "CE" qualifies the regolamento, not the treaty.
_CE_TRATTATO = re.compile(
    r"\bartt?(?:icol[oi]|\.)?\s*(\d{1,3})(?!\d)"
    r"(?:(?!regolament|direttiv|decision|raccomandazion)[^.;]|\b(?:nn?|lett|parr?)\.){0,45}?"
    r"[\s,]+((?-i:T?CE))\b", I)


def recognize_aliases(text: str, nonoverlap) -> List[Span]:
    spans = []
    for pat, value in _ALIAS_COMPILED:
        for m in pat.finditer(text):
            spans.append(Span(m.start(), m.end(), Entity.ALIAS, value, m.group(0)))
    for m in _CE_TRATTATO.finditer(text):
        if int(m.group(1)) <= 314:
            spans.append(Span(m.start(2), m.end(2), Entity.ALIAS, "TRATTATO_CE", m.group(2)))
    return nonoverlap(spans)


def alias_nir(alias: str, partition_field: str = "") -> Optional[str]:
    """Build the ``urn:nir`` for a national alias act (+ partition locator). Returns None for
    unknown or EU/international aliases. Date is left full; the URN layer trims it to year."""
    base = ALIAS_NIR.get(alias)
    if not base:
        return None
    urn = "urn:nir:" + base
    loc = partition_to_locator(partition_field)
    if loc:
        urn += "~" + loc
    return urn
