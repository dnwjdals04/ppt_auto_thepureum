import datetime

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from routers.api_plan import MELON, lyrics_options, plan_songs
from services import lyrics_store

router = APIRouter()
templates = Jinja2Templates(directory="templates")


def _store(request: Request):
    return request.app.state.store


@router.get("/")
def step1(request: Request):
    today = datetime.date.today()
    next_sunday = today + datetime.timedelta(days=(6 - today.weekday()) % 7)
    return templates.TemplateResponse(
        request=request,
        name="step1.html",
        context={"default_date": next_sunday.isoformat()},
    )


@router.get("/step/2")
def step2(request: Request, plan_id: str):
    store = _store(request)
    plan = store.get(plan_id)

    if not plan:
        return templates.TemplateResponse(
            request=request,
            name="step2.html",
            context={"plan_id": plan_id, "error": "plan not found"},
        )

    praise_count = int(plan.get("praise_count", 3))
    conti_songs = plan.get("conti_songs") or []
    conti_songs = conti_songs + [{"title": "", "form": ""}] * (praise_count - len(conti_songs))
    return templates.TemplateResponse(
        request=request,
        name="step2.html",
        context={
            "plan_id": plan_id,
            "praise_count": praise_count,
            "conti_songs": conti_songs,
            "error": plan.get("notice", ""),
        },
    )


@router.get("/step/select")
def step_select(request: Request, plan_id: str):
    plan = _store(request).get(plan_id)
    if not plan:
        return templates.TemplateResponse(
            request=request,
            name="step_select.html",
            context={"plan_id": plan_id, "error": "plan not found", "songs": []},
        )
    songs = [
        {"key": key, "title": s["title"], "artist": s.get("artist", ""), "options": lyrics_options(s)}
        for key, s in plan_songs(plan)
    ]
    return templates.TemplateResponse(
        request=request,
        name="step_select.html",
        context={"plan_id": plan_id, "songs": songs, "melon": MELON},
    )


@router.get("/step/3")
def step3(request: Request, plan_id: str):
    store = _store(request)
    plan = store.get(plan_id)

    if not plan:
        return templates.TemplateResponse(
            request=request,
            name="step3.html",
            context={"plan_id": plan_id, "error": "plan not found"},
        )

    # 템플릿에서 plan.songs.praise / plan.songs.offering / plan.songs.closing 사용
    return templates.TemplateResponse(
        request=request,
        name="step3.html",
        context={"plan_id": plan_id, "plan": plan},
    )


@router.get("/step/4")
def step4(request: Request, plan_id: str):
    store = _store(request)
    plan = store.get(plan_id)
    return templates.TemplateResponse(
        request=request,
        name="step4.html",
        context={
            "plan_id": plan_id,
            "has_plan": plan is not None,
            "date_str": (plan or {}).get("date", "").replace("-", ""),
            "songs": [
                {"key": key, "title": s["title"], "save_name": s.get("save_name") or lyrics_store.make_name(s["title"], s.get("artist", ""))}
                for key, s in (plan_songs(plan) if plan else [])
            ],
            "persistent": lyrics_store.persistent(),
            "missing": lyrics_store.missing(),
        },
    )