"""The whole path: load tasks, log in, agree, write, judge, settle, export, withdraw."""

import json

import pytest
from fastapi.testclient import TestClient

from annotation.app import create_app, wrong_script
from lipisetu.contracts import Query
from lipisetu.contracts.files import check_file

ADMIN = ("admin", "a-long-password")
NEEDS = [
    {
        "need_id": f"n{i}",
        "description_np": f"विवरण {i}",
        "description_en": "SECRET ENGLISH",
        "source_pid": "ne804-0",
        "topic": "test",
    }
    for i in (1, 2)
]
PLAN = [
    ("n1", "dev", "w1"),
    ("n1", "rom_human", "w2"),
    ("n1", "codemix", "w3"),
    ("n2", "rom_human", "w1"),
]
TASKS = [("w1", "n1", "ne804-0"), ("w2", "n1", "ne804-0"), ("w2", "n1", "ne804-1")]


def write_table(path, header, rows):
    lines = ["\t".join(header), *("\t".join(row) for row in rows)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.fixture
def folder(tmp_path):
    folder = tmp_path / "benchmark"
    folder.mkdir()
    text = "".join(json.dumps(need, ensure_ascii=False) + "\n" for need in NEEDS)
    (folder / "needs.jsonl").write_text(text, encoding="utf-8")
    write_table(folder / "writer_plan.tsv", ("need_id", "form", "writer_id"), PLAN)
    write_table(folder / "judging_tasks.tsv", ("judge_id", "need_id", "pid"), TASKS)
    return folder


@pytest.fixture
def app(folder, tmp_path, monkeypatch):
    monkeypatch.setenv("ANNOTATION_DB", str(tmp_path / "db/test.db"))
    monkeypatch.setenv("BENCHMARK_DIR", str(folder))
    monkeypatch.setenv("ADMIN_PASSWORD", ADMIN[1])
    return create_app()


@pytest.fixture
def admin(app):
    client = TestClient(app)
    client.auth = ADMIN
    loaded = client.post("/api/admin/load")
    assert loaded.json()["message"] == "2 needs, 4 writing tasks, 3 judging tasks"
    return client


def join(app, admin, person_id, consent=True):
    code = admin.post("/api/admin/people", json={"person_id": person_id}).json()["code"]
    client = TestClient(app)
    assert client.post("/api/login", json={"code": code.upper()}).status_code == 200
    if consent:
        assert client.post("/api/consent", json={"agree": True, "device": "phone"}).is_success
    return client


def write(client, need_id, form, text, status="done"):
    body = {"need_id": need_id, "form": form, "status": status, "text": text}
    return client.post("/api/writing", json=body)


def judge(client, pid, grade):
    return client.post("/api/judging", json={"need_id": "n1", "pid": pid, "grade": grade})


def test_login_and_consent_come_first(app, admin):
    assert TestClient(app).get("/api/writing").status_code == 401
    assert TestClient(app).post("/api/login", json={"code": "wrong"}).status_code == 401
    person = join(app, admin, "w1", consent=False)
    assert person.get("/api/me").json() == {"person_id": "w1", "consented": False}
    assert person.get("/api/writing").status_code == 403
    assert person.post("/api/consent", json={"agree": False}).status_code == 422


def test_writers_see_only_the_nepali_description_and_their_own_text(app, admin):
    first, second = join(app, admin, "w1"), join(app, admin, "w2")
    assert write(first, "n1", "dev", "नेपालको राजधानी").is_success
    tasks = second.get("/api/writing")
    assert tasks.json() == [
        {
            "need_id": "n1",
            "form": "rom_human",
            "description_np": "विवरण 1",
            "status": "open",
            "text": None,
        }
    ]
    assert "SECRET" not in second.get("/api/judging").text + tasks.text


def test_nobody_can_do_another_persons_task(app, admin):
    person = join(app, admin, "w3")
    assert write(person, "n1", "rom_human", "nepal").status_code == 404
    assert judge(person, "ne804-0", 2).status_code == 404


@pytest.mark.parametrize(
    ("form", "text", "ok"),
    [
        ("dev", "नेपालको GDP कति", True),
        ("dev", "nepal", False),
        ("rom_human", "nepal ko rajdhani", True),
        ("rom_human", "nepal को", False),
        ("codemix", "Nepal ko capital", True),
        ("codemix", "नेपालको capital", True),
        ("codemix", "नेपालको राजधानी", False),
    ],
)
def test_script_of_each_form(form, text, ok):
    assert (wrong_script(form, text) is None) is ok


def test_queries_are_exported_in_the_contract_format(app, admin, folder):
    person = join(app, admin, "w1")
    assert write(person, "n1", "dev", " ").status_code == 422
    assert write(person, "n1", "dev", "पहिलो").is_success
    assert write(person, "n1", "dev", " नेपालको \n राजधानी ").is_success
    assert write(person, "n2", "rom_human", None, status="unclear").is_success
    assert admin.post("/api/admin/export").is_success

    lines = (folder / "human_queries.jsonl").read_text(encoding="utf-8").splitlines()
    (query,) = map(Query.model_validate_json, lines)
    assert (query.qid, query.text, query.source) == ("n1-dev-w1", "नेपालको राजधानी", "human")


def test_judging_kappa_settling_and_qrels(app, admin, tmp_path):
    first, second = join(app, admin, "w1"), join(app, admin, "w2")
    assert judge(first, "ne804-0", 3).status_code == 422
    assert judge(first, "ne804-0", 2).is_success
    assert judge(second, "ne804-0", 1).is_success
    assert judge(second, "ne804-1", 0).is_success

    agreement = admin.get("/api/admin/overview").json()["agreement"]
    assert agreement["double_judged"] == 1
    assert agreement["kappa"] == 0
    assert [pair["pid"] for pair in agreement["open"]] == ["ne804-0"]
    assert admin.get("/api/admin/files/qrels.tsv").text == "n1 0 ne804-1 0\n"

    admin.post("/api/admin/settle", json={"need_id": "n1", "pid": "ne804-0", "grade": 2})
    assert admin.get("/api/admin/overview").json()["agreement"]["open"] == []
    qrels = tmp_path / "qrels.tsv"
    qrels.write_text(admin.get("/api/admin/files/qrels.tsv").text, encoding="utf-8")
    assert check_file(qrels) == []
    assert qrels.read_text() == "n1 0 ne804-0 2\nn1 0 ne804-1 0\n"
    assert "w1\tn1\tne804-0\t2" in admin.get("/api/admin/files/judgements.tsv").text


def test_withdrawing_deletes_the_work_and_the_access(app, admin):
    person = join(app, admin, "w1")
    write(person, "n1", "dev", "नेपाल")
    judge(person, "ne804-0", 2)
    assert person.post("/api/withdraw").is_success
    assert person.get("/api/me").status_code == 401
    assert admin.get("/api/admin/files/human_queries.jsonl").text == ""
    assert "w1" not in admin.get("/api/admin/files/judgements.tsv").text
    (row,) = admin.get("/api/admin/overview").json()["people"]
    assert row["withdrawn_at"] and not row["has_code"]


def test_loading_again_keeps_finished_work(app, admin, folder):
    person = join(app, admin, "w1")
    write(person, "n1", "dev", "नेपाल")
    write_table(folder / "writer_plan.tsv", ("need_id", "form", "writer_id"), [("n2", "dev", "w1")])
    assert admin.post("/api/admin/load").is_success
    tasks = {(t["need_id"], t["form"]): t["text"] for t in person.get("/api/writing").json()}
    assert tasks == {("n1", "dev"): "नेपाल", ("n2", "dev"): None}


def test_an_empty_database_does_not_replace_exported_files(admin, folder):
    (folder / "human_queries.jsonl").write_text("real work\n", encoding="utf-8")
    assert "nothing" in admin.post("/api/admin/export").json()["message"]
    assert (folder / "human_queries.jsonl").read_text(encoding="utf-8") == "real work\n"


def test_a_bad_file_changes_nothing(admin, folder):
    write_table(folder / "writer_plan.tsv", ("need_id", "form", "writer_id"), [("n9", "dev", "w1")])
    answer = admin.post("/api/admin/load")
    assert answer.status_code == 422 and "n9" in answer.json()["detail"]
    assert len(admin.get("/api/admin/overview").json()["writing"]) == 4


def test_admin_needs_the_password(app, monkeypatch):
    client = TestClient(app)
    for path in ("/admin", "/api/admin/overview", "/api/admin/files/qrels.tsv"):
        assert client.get(path).status_code == 401
        assert client.get(path, auth=("admin", "")).status_code == 401
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    assert TestClient(create_app()).get("/admin", auth=("admin", "")).status_code == 401
    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    with pytest.raises(SystemExit):
        create_app()


def test_real_names_and_other_sites_are_refused(admin):
    assert admin.post("/api/admin/people", json={"person_id": "Sita Rai"}).status_code == 422
    from_elsewhere = {"Sec-Fetch-Site": "cross-site"}
    assert admin.post("/api/admin/load", headers=from_elsewhere).status_code == 403
