"""The annotation tool's web server.

ADMIN_PASSWORD=... uvicorn --factory annotation.app:create_app --port 8100

Settings (environment):
  ADMIN_PASSWORD   at least 12 characters. Without it the admin page is off.
  ANNOTATION_DB    the SQLite file, by default data/annotation/annotation.db
  BENCHMARK_DIR    where tasks are read from and exports are written, by default data/benchmark
"""

import asyncio
import logging
import os
import re
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal

import yaml
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from annotation import files
from annotation.store import NEPAL, SESSION_DAYS, Store
from lipisetu.query.config import ROOT

log = logging.getLogger("uvicorn.error")

STATIC = Path(__file__).with_name("static")
# Change this when the consent text changes. Everyone is then asked again.
CONSENT_VERSION = "1"
MIN_PASSWORD = 12
EXPORT_HOUR = 1  # Nepal time
COOKIE = "session"

HumanForm = Literal["dev", "rom_human", "codemix"]
Grade = Annotated[int, Field(ge=0, le=2)]
Region = Literal[
    "koshi",
    "madhesh",
    "bagmati",
    "gandaki",
    "lumbini",
    "karnali",
    "sudurpashchim",
    "outside_nepal",
]

_DEVANAGARI = re.compile(r"[\u0904-\u0939\u0958-\u0961]")
_LATIN = re.compile(r"[A-Za-z]")


class Code(BaseModel):
    code: str = Field(max_length=64)


class Consent(BaseModel):
    agree: Literal[True]
    region: Region | None = None
    device: Literal["phone", "computer"] | None = None


class Writing(BaseModel):
    need_id: str
    form: HumanForm
    status: Literal["done", "skipped", "unclear"]
    text: str | None = Field(default=None, max_length=512)


class Judgement(BaseModel):
    need_id: str
    pid: str
    grade: Grade


class NewPerson(BaseModel):
    # A pseudonym such as w1. The pattern keeps real names and emails out.
    person_id: str = Field(pattern=r"^[a-z]{1,2}[0-9]{1,3}$")


def wrong_script(form: str, text: str) -> str | None:
    """Why the text cannot be a query of this form, or None if it can."""
    devanagari, latin = _DEVANAGARI.search(text), _LATIN.search(text)
    if form == "dev" and not devanagari:
        return "देवनागरीमा लेख्नुहोस्। / Write this one in Devanagari."
    if form == "rom_human" and (devanagari or not latin):
        return "रोमन अक्षरमा मात्र लेख्नुहोस्। / Use Roman letters only."
    if form == "codemix" and not latin:
        return "अङ्ग्रेजी शब्द पनि मिसाउनुहोस्। / Mix in some English words."
    return None


def passage_files() -> list[Path]:
    config = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    return [ROOT / config["passages"], ROOT / config["sample_passages"]]


async def export_every_night(store: Store, folder: Path) -> None:
    while True:
        now = datetime.now(NEPAL)
        next_run = now.replace(hour=EXPORT_HOUR, minute=0, second=0, microsecond=0)
        if next_run <= now:
            next_run += timedelta(days=1)
        await asyncio.sleep((next_run - now).total_seconds())
        try:
            written = await asyncio.to_thread(files.export, store, folder)
            log.info("nightly export to %s: %s", folder, written or "nothing to write")
        except Exception:
            log.exception("the nightly export failed")


def create_app() -> FastAPI:
    store = Store(Path(os.environ.get("ANNOTATION_DB", ROOT / "data/annotation/annotation.db")))
    folder = Path(os.environ.get("BENCHMARK_DIR", ROOT / "data/benchmark"))
    password = os.environ.get("ADMIN_PASSWORD", "")
    if password and len(password) < MIN_PASSWORD:
        raise SystemExit(f"ADMIN_PASSWORD needs at least {MIN_PASSWORD} characters")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        nightly = asyncio.create_task(export_every_night(store, folder))
        yield
        nightly.cancel()

    # No API docs: the site is public.
    app = FastAPI(title="LipiSetu annotation", lifespan=lifespan, docs_url=None, openapi_url=None)

    # Who is asking

    def signed_in(session: Annotated[str | None, Cookie()] = None) -> dict:
        person = store.person(session) if session else None
        if person is None:
            raise HTTPException(401, "Please log in.")
        return person

    def consented(person: Annotated[dict, Depends(signed_in)]) -> str:
        if person["consent_version"] != CONSENT_VERSION:
            raise HTTPException(403, "Please read and accept the consent page first.")
        return person["person_id"]

    def admin(credentials: Annotated[HTTPBasicCredentials, Depends(HTTPBasic())]) -> None:
        given = credentials.password.encode()
        if not password or not secrets.compare_digest(given, password.encode()):
            raise HTTPException(401, "Wrong password", headers={"WWW-Authenticate": "Basic"})

    Person = Annotated[str, Depends(consented)]
    AdminOnly = [Depends(admin)]

    @app.middleware("http")
    async def headers(request: Request, call_next) -> Response:
        # A browser resends the admin password on its own, so refuse writes from other sites.
        site = request.headers.get("sec-fetch-site", "none")
        if request.method != "GET" and site not in ("same-origin", "none"):
            return PlainTextResponse("Request from another site", 403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    # Pages

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/admin", dependencies=AdminOnly)
    def admin_page() -> FileResponse:
        return FileResponse(STATIC / "admin.html")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    # Writers and judges

    @app.post("/api/login")
    def login(body: Code, request: Request, response: Response) -> dict:
        token = store.login(body.code.strip().lower().replace("-", ""))
        if token is None:
            raise HTTPException(401, "यो कोड मिलेन। / This code is not valid.")
        response.set_cookie(
            COOKIE,
            token,
            max_age=SESSION_DAYS * 24 * 3600,
            httponly=True,
            samesite="lax",
            secure=request.headers.get("x-forwarded-proto", request.url.scheme) == "https",
        )
        return {"ok": True}

    @app.post("/api/logout")
    def logout(response: Response, session: Annotated[str | None, Cookie()] = None) -> dict:
        if session:
            store.logout(session)
        response.delete_cookie(COOKIE)
        return {"ok": True}

    @app.get("/api/me")
    def me(person: Annotated[dict, Depends(signed_in)]) -> dict:
        return {
            "person_id": person["person_id"],
            "consented": person["consent_version"] == CONSENT_VERSION,
        }

    @app.post("/api/consent")
    def consent(body: Consent, person: Annotated[dict, Depends(signed_in)]) -> dict:
        store.consent(person["person_id"], CONSENT_VERSION, body.region, body.device)
        return {"ok": True}

    @app.post("/api/withdraw")
    def withdraw(response: Response, person: Annotated[dict, Depends(signed_in)]) -> dict:
        store.withdraw(person["person_id"])
        response.delete_cookie(COOKIE)
        return {"ok": True}

    @app.get("/api/writing")
    def writing(person: Person) -> list[dict]:
        return store.writing_tasks(person)

    @app.post("/api/writing")
    def write(body: Writing, person: Person) -> dict:
        text = None
        if body.status == "done":
            text = (body.text or "").strip()
            if not text:
                raise HTTPException(422, "पहिले खोज लेख्नुहोस्। / Write a search first.")
            if problem := wrong_script(body.form, text):
                raise HTTPException(422, problem)
        if not store.write(person, body.need_id, body.form, body.status, text):
            raise HTTPException(404, "This task is not yours.")
        return {"ok": True}

    @app.get("/api/judging")
    def judging(person: Person) -> list[dict]:
        return store.judging_tasks(person)

    @app.post("/api/judging")
    def judge(body: Judgement, person: Person) -> dict:
        if not store.judge(person, body.need_id, body.pid, body.grade):
            raise HTTPException(404, "This task is not yours.")
        return {"ok": True}

    # Admin

    @app.get("/api/admin/overview", dependencies=AdminOnly)
    def overview() -> dict:
        return {
            "people": store.people(),
            "writing": store.writing_progress(),
            "judging": store.judging_progress(),
            "agreement": files.agreement(store),
        }

    @app.post("/api/admin/people", dependencies=AdminOnly)
    def new_person(body: NewPerson) -> dict:
        return {"person_id": body.person_id, "code": store.new_code(body.person_id)}

    @app.post("/api/admin/load", dependencies=AdminOnly)
    def load() -> dict:
        try:
            return {"message": files.load(store, folder, passage_files())}
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/api/admin/settle", dependencies=AdminOnly)
    def settle(body: Judgement) -> dict:
        store.settle(body.need_id, body.pid, body.grade)
        return {"ok": True}

    @app.post("/api/admin/export", dependencies=AdminOnly)
    def export() -> dict:
        try:
            written = files.export(store, folder)
            return {"message": "Written: " + (", ".join(written) or "nothing, no work yet")}
        except OSError as exc:
            raise HTTPException(500, f"Cannot write to {folder}: {exc.strerror}") from exc

    @app.get("/api/admin/files/{name}", dependencies=AdminOnly)
    def download(name: str) -> PlainTextResponse:
        make = (files.EXPORTS | {"qrels.tsv": files.qrels}).get(name)
        if make is None:
            raise HTTPException(404, "No such file")
        return PlainTextResponse(
            make(store), headers={"Content-Disposition": f'attachment; filename="{name}"'}
        )

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
