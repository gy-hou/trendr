"""Offline tests of local PDF holdings, attribution and the institution digest."""

import hashlib
import json

import pytest

from engine.radar.resources import resources


def org(name):
    return dict(
        id=name,
        name=name,
        group="test",
        country="Example A",
        region="北美洲",
        focus="urban design",
        url=f"https://{name}.example/research",
    )


def entry(name, stamp):
    return dict(
        org=name,
        title="Test article",
        url=f"https://{name}.example/{stamp}",
        topic="shade",
        summary="A synthetic example",
        question="Reproducible?",
        source="Research page",
        date=stamp,
    )


class Archive:
    def __init__(self, root):
        self.directory = root / "资料"
        self.target = root / "reader" / "radar.html"
        content = b"%PDF-1.4\n%%EOF\n"
        digest = hashlib.sha256(content).hexdigest()
        self.pdf = self.target.parent / "馆藏原文" / f"{digest}.pdf"
        self.pdf.parent.mkdir(parents=True)
        self.pdf.write_bytes(content)
        self.paper = dict(
            id="A001",
            category="A",
            key="local-1",
            title="Test PDF",
            topic="shade",
            files=[dict(sha256=digest)],
        )
        self.labels = {"A001": dict(key="local-1", institutions=["School"], basis="PDF 第 1 页")}
        self.candidates = {
            "online-1": dict(institutions=["Lab"], basis="Byline", source="https://lab.example/paper")
        }
        self.school = dict(orgs=[org("school")], items=[entry("school", "2026-12-21")])
        self.lab = dict(orgs=[org("lab")], items=[])
        self.checks = [
            dict(org=name, url=org(name)["url"], status="ok", note="Checked") for name in ("lab", "school")
        ]
        self.settings = {"baseline": "2026-12-21"}
        self.stamp = "2026-12-28"
        self.items = [entry("lab", self.stamp)]

    def load(self):
        docs = {
            "馆藏": {"items": [self.paper]},
            "本地机构": self.labels,
            "候选机构": self.candidates,
            "全球观察/设置": self.settings,
            "全球观察/高校": self.school,
            "全球观察/实验室": self.lab,
            f"全球观察/周报/{self.stamp}": {"checks": self.checks, "items": self.items},
        }
        for name, doc in docs.items():
            path = self.directory / f"{name}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return resources(self.directory, self.target)


@pytest.fixture
def archive(tmp_path):
    return Archive(tmp_path)


def test_optional_resources_stay_out_of_portable_reader(tmp_path):
    assert resources(None, tmp_path / "radar.html") == {}


def test_load_joins_local_labels_and_keeps_distinct_source_records(archive):
    result = archive.load()
    assert result["holdings"]["items"] == [dict(archive.paper, byline=archive.labels["A001"])]
    assert result["affiliations"] == archive.candidates
    digest = result["digest"]
    assert {o["id"]: o["kind"] for o in digest["orgs"]} == {"school": "school", "lab": "lab"}
    assert digest["issues"] == [
        {"stamp": "2026-12-21", "items": archive.school["items"], "checks": []},
        {"stamp": archive.stamp, "items": archive.items, "checks": archive.checks},
    ]


def test_unattributed_paper_does_not_inherit_candidate_label(archive):
    archive.labels.clear()
    assert archive.load()["holdings"]["items"][0]["byline"]["institutions"] == []


@pytest.mark.parametrize("case", ["missing", "symlink", "traversal"])
def test_pdf_must_be_a_local_copy_named_by_digest(archive, case):
    outside = archive.target.parent / "outside.pdf"
    archive.pdf.rename(outside)
    if case == "symlink":
        archive.pdf.symlink_to(outside)
    elif case == "traversal":
        archive.paper["files"][0]["sha256"] = "../outside"
    with pytest.raises(ValueError, match="PDF|local copy"):
        archive.load()


def test_reused_id_cannot_attach_another_papers_byline(archive):
    archive.labels["A001"]["key"] = "old-key"
    with pytest.raises(ValueError, match="A001"):
        archive.load()


@pytest.mark.parametrize(
    "changes",
    [
        {"source": ""},
        {"source": "file:///tmp/test.pdf"},
        {"basis": " "},
        {"institutions": [""]},
    ],
)
def test_candidate_labels_need_an_institution_and_public_evidence(archive, changes):
    archive.candidates["online-1"].update(changes)
    with pytest.raises(ValueError):
        archive.load()


def test_empty_week_preserves_checks_and_prior_issue(archive):
    archive.items.clear()
    archive.checks[0].update(status="failed", note="Unavailable")
    archive.checks[1].update(status="partial", note="Archive unavailable")
    initial, weekly = archive.load()["digest"]["issues"]
    assert initial["items"] == archive.school["items"]
    assert weekly == dict(stamp=archive.stamp, items=[], checks=archive.checks)


@pytest.mark.parametrize(
    "covered", [[], ["lab"], ["lab", "lab"], ["lab", "other"], ["school", "lab", "lab"]]
)
def test_empty_week_still_requires_one_check_per_institution(archive, covered):
    archive.items.clear()
    archive.checks = [dict(archive.checks[0], org=name) for name in covered]
    with pytest.raises(ValueError, match="coverage"):
        archive.load()


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "unknown"},
        {"status": "failed"},
        {"note": " "},
        {"url": "http://lab.example"},
    ],
)
def test_new_entries_need_a_valid_nonfailed_check(archive, changes):
    archive.checks[0].update(changes)
    with pytest.raises(ValueError):
        archive.load()


@pytest.mark.parametrize("stamp", ["2026-12-21", "2026-12-14", "2026-11-31"])
def test_issue_date_must_be_valid_and_after_baseline(archive, stamp):
    archive.items.clear()
    archive.stamp = stamp
    with pytest.raises(ValueError):
        archive.load()


@pytest.mark.parametrize(
    "published", ["2026-12-29", "2026-12-32", "28/12/2026", "2026-12", "2026-12-20", ""]
)
def test_invalid_or_future_publication_date(archive, published):
    archive.items[0]["date"] = published
    with pytest.raises(ValueError):
        archive.load()


def test_institution_ids_cannot_overlap(archive):
    archive.lab["orgs"][0]["id"] = "school"
    with pytest.raises(ValueError, match="institution"):
        archive.load()


def test_unknown_institution_cannot_supply_an_entry(archive):
    archive.items[0]["org"] = "unknown"
    with pytest.raises(ValueError, match="institution"):
        archive.load()


@pytest.mark.parametrize("prior_issue", [False, True])
def test_duplicate_link_ignores_query_fragment_and_trailing_slash(archive, prior_issue):
    previous = archive.school["items"][0] if prior_issue else archive.items[0]
    archive.items.append(dict(previous, date=archive.stamp, url=previous["url"] + "/?src=feed#top"))
    with pytest.raises(ValueError, match="Repeated digest item"):
        archive.load()


@pytest.mark.parametrize(
    "bad", [{"region": ""}, {"region": "Example C"}, {"bylineNames": "Example Lab"}, {"bylineNames": [None]}]
)
def test_directory_rejects_missing_geography_and_ambiguous_aliases(archive, bad):
    archive.school["orgs"][0].update(bad)
    with pytest.raises(ValueError):
        archive.load()


def test_global_directory_retains_geography_and_aliases(archive):
    archive.lab["orgs"][0].update(region="欧洲", country="Example C", bylineNames=["Lab C"])
    result = archive.load()["digest"]["orgs"]
    assert {org["region"] for org in result} == {"北美洲", "欧洲"}
    assert result[1]["bylineNames"] == ["Lab C"]


def test_digest_country_scope_applies_to_each_institution(archive):
    archive.settings["allowedCountries"] = ["Example A"]
    assert len(archive.load()["digest"]["orgs"]) == 2
    archive.lab["orgs"][0]["country"] = "Example B"
    with pytest.raises(ValueError, match="outside the monitored countries"):
        archive.load()


@pytest.mark.parametrize("invalid", [None, [], "Example A", ["Example A", "Example A"], [""]])
def test_invalid_digest_scope_cannot_enable_all_countries(archive, invalid):
    archive.settings["allowedCountries"] = invalid
    with pytest.raises(ValueError, match="allowedCountries"):
        archive.load()
