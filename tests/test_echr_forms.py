"""Strasbourg citations as written in case lists, with and without a delivery date."""
from dataclasses import replace

import pytest

from linkengine import LinkEngine, echr, urn_to_text
from linkengine.echr_citations import find_citations

ENG = LinkEngine()
VEGOTEX = "Vegotex International S.A. c. Belgio"
GRAND = "ECLI:CE:ECHR:2022:1103JUD004981209"
CHAMBER = "ECLI:CE:ECHR:2020:1110JUD004981209"


def test_formation_belongs_to_one_citation():
    text = f"{VEGOTEX} [GC], n. 49812/09; {VEGOTEX}, n. 49812/09"
    result = ENG.extract(text)
    first, second = result.rows
    assert first["section"] == "GC" and first["urn"] == GRAND
    assert second["section"] == second["urn"] == ""
    assert set(result.references[1].attrs["candidates"]) == {CHAMBER, GRAND}
    assert [text[r.start:r.end] for r in result.references] == text.split("; ")


@pytest.mark.parametrize("text", [
    f"{VEGOTEX} [GC]",
    f"*{VEGOTEX}* [GC], n. 49812/09",
    f"Corte EDU, Grande Camera, {VEGOTEX}, n. 49812/09",
    f"{VEGOTEX}, n. 49812/09, 03/11/2022",
    "Vegotex International S.A. v. Belgium, no. 49812/09, §§ 47-49, 3 November 2022",
])
def test_one_grand_chamber_judgment(text):
    row, = ENG.extract(text).rows
    assert row["urn"] == GRAND
    assert "appnos" not in row


def test_no_formation_in_older_dictionary():
    old = echr.Index(replace(j, chamber="") for j in echr.index().by_appno["49812/09"])
    assert old.resolve(appnos=["49812/09"], chamber="GC").status == "ambiguous"


def test_several_grand_chamber_judgments_still_ambiguous():
    result = ENG.extract("Loizidou c. Turchia [GC], n. 15318/89")
    assert result.rows[0]["urn"] == ""
    assert len(result.references[0].attrs["candidates"]) == 3


def test_decision_and_judgment_on_the_same_application():
    text = "Malhous v. the Czech Republic (dec.) [GC], no. 33071/96, ECHR 2000-XII"
    row, = ENG.extract(text).rows
    assert row["urn"] == "ECLI:CE:ECHR:2000:1213DEC003307196"
    assert row["doc-type"] == "DEC" and row["section"] == "GC"


@pytest.mark.parametrize("text", [
    f"{VEGOTEX} [GC], n. 49812/09, 10 novembre 2020",
    "Jussila c. Italia [GC], n. 73053/01",
    "Ferrazzini c. Finlandia [GC], n. 73053/01",
    "Jussila c. Finlandia (dec.) [GC], n. 73053/01",
    "A e B c. Norvegia [GC], nn. 24130/11 e 73053/01",
    "A e B c. Norvegia [GC], nn. 24130/11 e 99999/99",
])
def test_conflicting_details_leave_no_identifier(text):
    row, = ENG.extract(text).rows
    assert row["urn"] == ""


def test_joined_applications_and_a_numeric_date():
    text = "A and B v. Norway [GC], nos. 24130/11 and 29758/11, 15/11/2016"
    c, = find_citations(text)
    assert c.appnos == ["24130/11", "29758/11"] and c.date == "2016-11-15"
    row, = ENG.extract(text).rows
    assert row["urn"] == "ECLI:CE:ECHR:2016:1115JUD002413011"


def test_applicant_initials_can_look_like_a_decree():
    row, = ENG.extract("D.M. c. Italia, n. 41828/98").rows
    assert row["urn"] == "ECLI:CE:ECHR:2000:0405JUD004182898"


@pytest.mark.parametrize("text, urn", [
    ("art. 1 CEDU", "CONV_EU_DIR_UOMO~art1"),
    ("art. 1 Prot. n. 1 CEDU", "CONV_EU_DIR_UOMO_P1~art1"),
    ("art. 4 del Protocollo n. 7 alla CEDU", "CONV_EU_DIR_UOMO_P7~art4"),
])
def test_protocol_and_convention_are_distinct(text, urn):
    assert ENG.extract(text).rows[0]["urn"] == urn
    assert ENG.extract(urn_to_text(urn)).rows[0]["urn"] == urn
    assert not ENG.extract("art. 4 del Protocollo n. 7").rows
