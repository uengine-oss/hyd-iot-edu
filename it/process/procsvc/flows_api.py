"""B3: bpmn.io 그림 가져오기 API — 매핑 · 사전 검사 · 판본 등록 · 그림 다시 받기 · 기준으로 되돌리기.

  GET  /api/flows/catalog                        단계 종류(기준 정의에서 읽은 것 + 일반 단계)와 먼저 보일 차례 · 역할 · 에이전트 · 경보와 지금 받는 흐름
  POST /api/flows/import {xml, file_name, definition_id?, same_flow?}
                                                 .bpmn 읽기 → 같은 흐름 id 의 앞선 매핑 유지 → 초안 저장 → 사전 검사 결과. 앞 그림과 단계가 거의 다르거나
                                                 (그냥 가져왔는데) 그림에 적은 이름이 다르면
                                                 저장하지 않고 409 로 새 흐름인지 묻는다(detail.confirm) — same_flow=true 면 고친 그림으로 받는다
  GET  /api/flows                                내가 가져온 흐름(초안) · 등록한 판본 · 경보에 배포한 흐름 — 강사가 설치한 수업 흐름은 class_flow 표시
  GET  /api/flows/{id}                           초안 하나(그림 원문 · 읽은 그림 · 매핑 · 사전 검사 · 판본 · 등록 판본 · 배포 판본과 같은가)
  PUT  /api/flows/{id}/mapping {mapping}         매핑 저장 + 사전 검사(기본 제공 흐름의 매핑은 저장하지 않는다). 화면이 고칠 때마다 저절로 부르므로 덜 정한
                                                 설정도 그대로 저장하고, 모자란 것은 검사 결과로만 말한다
  POST /api/flows/{id}/check {mapping?}          사전 검사만(저장 없음)
  POST /api/flows/{id}/register {mapping?, by}   검사 통과 시 새 판본 등록(정의 JSON + .bpmn 원본). 운영 판본 포인터는 그대로(배포는 B4)
  POST /api/flows/{id}/withdraw {by, reason}     내 흐름 하나만 경보에서 내린다(flow_deploy.withdraw)
  GET  /api/flows/{id}/versions/{v}/bpmn         그 판본의 그림(.bpmn) 내려받기 — 가져온 흐름은 등록한 원본, 기본 제공 흐름은 정의 옆의 그림 파일.
                                                 그림이 없는 판본은 204(내용 없음), 없는 판본은 404
  POST /api/flows/reset {by}                     기준으로 되돌리기: 내가 가져온 정의 · 판본 · 초안만 지움
  DELETE /api/flows/{id}?by=                     학생 흐름 하나 지우기

거절은 사람이 읽을 사유(와 칸 위치): {reason, problems?:[{where:{kind, kind_label, id, name}, field, reason}]} — 모든 거절이 같은 모양이다.
누른 사람(by)은 등록 · 되돌리기 · 지우기의 감사 기록에 남는다(P5-18).
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import HTTPException

from hydcommon.words import josa, particle
from .inbox import NOT_A_PERSON
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import bpmn_import, course_policy, flow_deploy, mcp_dependencies
from .bpmn_store import NO_DRAFT, FlowBusy, FlowStore

#: 수업 흐름 설치(course_bootstrap — 시작 스크립트의 서버 안 호출, 수업 흐름 표시는 그 길만 보낼 수 있다)의 등록 행위자
BOOTSTRAP_ACTOR = "시작 스크립트(기본 제공 흐름 설치)"


class ImportReq(BaseModel):
    xml: str
    file_name: str | None = None
    definition_id: str | None = None
    same_flow: bool = False           # 새 흐름이 아니라 고친 그림이라고 학생이 답했다
    # 수업 흐름 설치(course_bootstrap — 시작.bat, 프로세스 안 호출)만 true — 지금 수업 흐름으로 배포된 흐름 id 를 다시 가져온다.
    class_flow: bool = False


class MappingReq(BaseModel):
    mapping: dict | None = None
    class_flow: bool = False          # 수업 흐름의 판본 등록은 수업 흐름 설치(course_bootstrap)만 이 표시를 보낸다 — 밖에서 보내면 course_policy 가 거절한다
    by: str | None = Field(default=None, max_length=200)     # 등록한 사람(등록에서만 — 수업 흐름 설치는 BOOTSTRAP_ACTOR)


class ResetReq(BaseModel):
    by: str = Field(default="", max_length=200)          # 빈 값 · 본문 없음은 _who 가 학생이 알아듣는 문장으로 거절(422 꼴이 아니라)


class WithdrawReq(ResetReq):
    reason: str = Field(default="", max_length=2000)


def default_base_loader(rt) -> dict:
    """부품의 원천 = 기준 정의 파일(it/process/definitions/<PROCESS_DEFINITION_FILE>). 학생 판본이 배포돼도 부품은 기준에서 읽는다.
    파일이 없으면 다른 정의로 대신하지 않고 그 자리와 함께 실패한다(P5-15)."""
    from . import instance_mode
    path = Path(instance_mode.DEFINITIONS_DIR) / instance_mode.DEFINITION_FILE
    if not path.is_file():
        raise RuntimeError(f"기준 정의 파일 {path}{particle(path, '이')} 없어 단계 종류 목록을 만들 수 없습니다. 이미지의 정의 폴더를 확인하세요")
    return json.loads(path.read_text(encoding="utf-8"))


def _who(rt, by) -> str:
    """누른 사람 = 포털의 「나」(사용자 표의 사람 user:*). 빈 값은 400, 이름만 적은 자유 입력 · 없는 사람은 403 — 이력에 지어낸 이름이 남지 않게
    (사람 확인은 inbox.require_person 한 곳)."""
    who = by.strip() if isinstance(by, str) else ""
    if not who:
        raise HTTPException(400, {"reason": NOT_A_PERSON})
    from .inbox import require_person
    try:
        require_person(rt.repo, rt.tenant_id, who)
    except PermissionError as e:
        raise HTTPException(403, {"reason": str(e)}) from None
    return who


def _settled(value):
    """단계 설정에서 비어 있는 칸을 뺀 것 — 「지금 초안이 등록한 판본과 같은가」를 칸을 열었다 닫은 흔적(빈 글 · 빈 목록)으로 가르지 않게."""
    if isinstance(value, dict):
        out = {k: _settled(v) for k, v in value.items()}
        return {k: v for k, v in out.items() if v not in (None, "", [], {})}
    return [_settled(v) for v in value] if isinstance(value, list) else value


def register(app, *, runtime_factory, audit=lambda *a, **k: None, base_loader=default_base_loader):
    def runtime():
        rt = runtime_factory()
        if rt is None:
            from .instances import NOT_READY      # 런타임 모듈 — 이 모듈이 먼저 읽혀도 순환 import 가 되지 않게 여기서
            raise HTTPException(503, NOT_READY)            # 「켜지는 중」은 다른 경로와 같은 모양(detail = 글)
        return rt

    async def run(fn):
        try:
            return await asyncio.get_running_loop().run_in_executor(None, fn)
        except KeyError as exc:
            raise HTTPException(404, {"reason": str(exc.args[0]) if exc.args else "찾을 수 없습니다"}) from exc

    def catalog_of(rt) -> dict:
        return bpmn_import.catalog(base_loader(rt), rt.repo.list_users(None, rt.tenant_id))

    def class_flows(rt) -> dict[str, str]:
        """강사가 설치한 수업 흐름(배포의 주인이 수업) id → 이름. 학생은 읽기만 한다(매핑 열기) — 지우기 · 매핑 저장 · 등록은 하지 않는다."""
        out = {}
        for h in rt.repo.deployed_heads(rt.tenant_id):
            if h.get('class_flow'):
                out[h['id']] = rt.definition_for({'proc_def_id': h['id'], 'tenant_id': rt.tenant_id, 'proc_def_version': h['prod_version']}).name
        return out

    def ctx_for(rt, store, cat, def_id, draft, classes) -> dict:
        # 경보로 열리는 기본 제공 흐름의 이름: 수업 흐름 · 기준 흐름 · 받는 흐름이 없는 경보가 가는 현장 검토 흐름(rt.reference_ids)
        taken = {name: did for did, name in classes.items()} | {rt.defn.name: rt.defn.id}
        for rid in sorted(set(getattr(rt, 'reference_ids', None) or ()) - {rt.defn.id}):
            row = rt.repo.get_proc_def(rid, rt.tenant_id)
            if not row or not row.get('name'):
                raise LookupError(f"기본 제공 흐름 '{rid}'의 등록된 정의를 찾을 수 없습니다 — 흐름 이름 검사를 할 수 없습니다")
            taken[row['name']] = rid
        others = {str((d.get('mapping') or {}).get('name') or '').strip() for d in store.drafts() if d['proc_def_id'] != def_id}
        policy = app.state.course
        # 기본 제공 흐름의 AI 단계는 제 자리(course_policy.AI_SLOTS)가 있다 — 저장된 답 검사는 학생 흐름에만 한다
        ai = None if def_id in classes or not course_policy.student_flow(def_id) else (
            lambda tool, agent, pattern, names: policy.student_slot(tool, agent, pattern, names=names))
        return {"catalog": cat, "definition_id": def_id, "version": store.next_version(def_id), "file_name": draft.get("file_name"),
                "xml_sha256": bpmn_import.xml_sha256(draft["bpmn"]), "name": None, "taken_names": taken, "other_names": others - {''}, "ai": ai}

    def read_only(rt, store, def_id, classes) -> str | None:
        """고칠 수 없는 흐름(기본 제공)이면 그 까닭, 학생 흐름이면 None. 단계 설정 저장 · 등록 · 화면의 「등록할 수 있는가」가 같은 문장을 쓴다."""
        if def_id in classes:
            return f"{josa(f'「{classes[def_id]}」', '은')} 기본 제공 흐름이라 읽기만 합니다. 고쳐 쓰려면 그림을 받아 「흐름 구분 이름」을 다르게 적고 [흐름 가져오기]로 넣으세요"
        if store.is_protected(def_id):
            return course_policy.Policy.REASONS['edit_flow']
        return None

    def state_of(rt, store, def_id, draft, mapping, deployed) -> dict:
        """지금 초안이 마지막 등록 판본 · 배포 판본과 같은가, 배포한 흐름이면 어느 경보를 실제로 받는가 — 화면이 다음 할 일(등록 · 배포 · 시작)을 이것으로 정한다.
        전에는 판본이 하나라도 있으면 할 일이 끝난 것으로 보아, 고친 그림을 등록해도 [배포]가 나오지 않고 고치기 전 판본으로 돌았다."""
        last = store.last_imports().get(def_id)
        same = bool(last) and last["sha256"] == bpmn_import.xml_sha256(draft["bpmn"]) and _settled(last["mapping"]) == _settled(mapping)
        head = next((f for f in deployed if f["definition"] == def_id), None)
        version = rt.repo.deployed_version(def_id, rt.tenant_id)
        return {"latest_version": last["version"] if last else None, "same_as_latest": same, "deployed_version": version,
                "same_as_deployed": same and version == last["version"],
                "alerts": {k: head[k] for k in ("state", "patterns", "opens", "taken")} if head else None}

    def view(rt, store, cat, def_id, draft, mapping, report=None, *, bootstrap=False, picture=False) -> dict:
        parsed = bpmn_import.parse_bpmn(draft["bpmn"])
        classes = class_flows(rt)
        result = bpmn_import.check(parsed, mapping, ctx_for(rt, store, cat, def_id, draft, classes))
        from .instance_mode import EFFECT_MCP_SERVERS
        result['dependencies'] = mcp_dependencies.for_repo(rt.repo, rt.tenant_id, parsed, mapping, tuple(EFFECT_MCP_SERVERS))
        reason = None if bootstrap else read_only(rt, store, def_id, classes)      # 기본 제공 흐름 설치(course_bootstrap)는 그 설치가 등록한다
        return {"definition_id": def_id, "name": result["definition"]["processDefinitionName"], "file_name": draft.get("file_name"),
                "saved_at": draft.get("updated_at"), "parsed": parsed, "mapping": mapping, **({"bpmn": draft["bpmn"]} if picture else {}),
                "reimport": report, "check": result, "next_version": result["definition"]["version"],
                "versions": store.versions(def_id), "base": cat["base"], "class_flow": def_id in classes,
                "state": state_of(rt, store, def_id, draft, mapping, flow_deploy.routes(rt)["flows"]),
                "register": {"allowed": reason is None, "reason": reason}}

    def course(check):
        """수업 경계(course_policy) 판정 — 거절은 학생이 읽을 까닭과 403."""
        try:
            check(app.state.course)
        except course_policy.AccessDenied as exc:
            raise HTTPException(403, {"reason": str(exc)}) from None

    def draft_of(store, def_id) -> dict:
        draft = store.get_draft(def_id)
        if draft is None:
            raise KeyError(NO_DRAFT)
        return draft

    def editable(rt, store, def_id) -> None:
        """단계 설정을 고칠 수 있는 흐름인가 — 기본 제공 흐름은 읽기만(그 초안을 바꾸면 강사 흐름의 다음 설치가 학생 설정을 이어받는다)."""
        reason = read_only(rt, store, def_id, class_flows(rt))
        if reason:
            raise HTTPException(409, {"reason": reason})

    def mapping_of(req: MappingReq, draft) -> dict:
        mapping = req.mapping if isinstance(req.mapping, dict) else (draft.get("mapping") or {})
        try:                                   # 두 단계 공통 대용량 한도(P5-21) — 등록뿐 아니라 저장 · 검사에서도, 수업 경계 정본의 함수 하나
            course_policy.within_text_max(mapping, '흐름의 단계 설정')
        except course_policy.AccessDenied as e:
            raise HTTPException(400, {"reason": str(e)}) from None
        return mapping

    def free_id(rt, store, def_id) -> str:
        """이미 쓰는 이름과 겹치지 않는 흐름 구분 이름 하나(Process_1 → Process_1_2)."""
        used = {d["proc_def_id"] for d in store.drafts()} | {v["id"] for v in store.versions()} | set(class_flows(rt))
        stem, n = def_id[:58], 2
        while f"{stem}_{n}" in used or store.is_protected(f"{stem}_{n}"):
            n += 1
        return f"{stem}_{n}"

    @app.get("/api/flows/catalog")
    async def flows_catalog():
        rt = runtime()
        def work():
            cat = catalog_of(rt)
            now = {r["pattern"]: {k: r[k] for k in ("definition", "name", "version", "mine")} for r in flow_deploy.routes(rt)["routes"]}
            return dict(cat, patterns_info=[dict(p, now=now.get(p["pattern"])) for p in cat["patterns_info"]])
        return await run(work)

    @app.post("/api/flows/import")
    async def flows_import(req: ImportReq):
        rt = runtime()
        def work():
            try:
                parsed = bpmn_import.parse_bpmn(req.xml)
            except bpmn_import.BpmnError as e:
                raise HTTPException(400, {"reason": str(e), "problems": e.problems}) from None
            def_id = (req.definition_id or "").strip() or bpmn_import.suggest_definition_id(parsed)
            if not bpmn_import.valid_definition_id(def_id):
                raise HTTPException(400, {"reason": f"흐름 구분 이름 「{def_id}」{particle(def_id, '은')} 쓸 수 없습니다. 영문자로 시작하고 영문 · 숫자 · _ . - 만 63자까지 적으세요(예: my_cooling)"})
            store = FlowStore(rt.repo, rt.tenant_id)
            if not req.class_flow:
                # 기본 제공 흐름의 이름으로 가져오면 강사 초안을 덮고, 등록 · 배포하면 수업 흐름 표시가 없는 판본이 경보를 가져가 [기준 흐름으로 되돌리기]가
                # 그 흐름을 내렸다(B · C 버튼 멈춤, 2026-10-25). 판정은 기본 제공 id 목록과 지금 배포의 수업 흐름 표시로 한다.
                if not course_policy.student_flow(def_id) or store.is_protected(def_id) or def_id in class_flows(rt):
                    raise HTTPException(409, {"reason": f"「{def_id}」{particle(def_id, '은')} 기본 제공 흐름이 쓰는 이름입니다. 「흐름 구분 이름」에 다른 이름을 적으세요(예: my_{def_id.split('_')[-1]})"})
                course(lambda policy: policy.import_flow(req.xml, def_id))
            elif store.is_protected(def_id):
                raise HTTPException(409, {"reason": f"「{def_id}」{particle(def_id, '은')} 기본 제공 흐름이 쓰는 이름입니다. 「흐름 구분 이름」에 다른 이름을 적으세요"})
            cat = catalog_of(rt)
            old = store.get_draft(def_id)
            mapping, report = bpmn_import.merge_mapping(parsed, (old or {}).get("mapping"), cat)
            if old and not req.class_flow and not req.same_flow:
                # 앞 그림 파일을 고쳐 새 흐름을 만들면 흐름 구분 이름이 그대로라 앞 흐름이 말없이 덮였다 — 저장하기 전에 묻는다. 단계가 거의 다르거나, [고친 그림 가져오기]가
                # 아니라 그냥 가져왔는데 그림에 적은 이름이 앞 그림과 다를 때다(정기 정비를 고친 예비품 구매 그림은 여섯 단계 가운데 넷이 같아 묻지 않았다 — 2026-12-24 10회차)
                name, drawn, far = (old.get("mapping") or {}).get("name") or def_id, parsed["process"]["name"], bpmn_import.mostly_different(parsed, report)
                other = not (req.definition_id or "").strip() and drawn and drawn != bpmn_import.parse_bpmn(old["bpmn"])["process"]["name"]
                if far or other:
                    why = "단계가 거의 다릅니다" if far else f"그림에 적은 이름은 「{drawn}」입니다"
                    raise HTTPException(409, {"reason": f"「{name}」{particle(name, '과')} 흐름 구분 이름이 같은데 {why}. 새 흐름인가요, 고친 그림인가요?",
                                              "confirm": {"definition_id": def_id, "name": name, "kept": len(report["kept"]), "dropped": len(report["dropped"]),
                                                          "new": len(report["new"]), "suggest": free_id(rt, store, def_id), **({} if far else {"drawn": drawn})}})
            if not req.class_flow:
                mapping = course_policy.imported_mapping(req.xml, mapping, old is not None)
            report["previous"] = old is not None
            draft = {"bpmn": req.xml, "file_name": req.file_name}
            draft["updated_at"] = store.save_draft(def_id, req.xml, req.file_name, mapping)
            return view(rt, store, cat, def_id, draft, mapping, report, bootstrap=req.class_flow, picture=True)
        return await run(work)

    @app.get("/api/flows")
    async def flows_list():
        rt = runtime()
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            classes, last = class_flows(rt), store.last_imports()
            deployed = [dict({k: f[k] for k in ("definition", "name", "version", "class_flow", "state", "patterns", "opens", "taken")}) for f in flow_deploy.routes(rt)["flows"]]

            def row(d):
                before, bpmn = last.get(d["proc_def_id"]), d.pop("bpmn")
                same = bool(before) and before["sha256"] == bpmn_import.xml_sha256(bpmn) and _settled(before["mapping"]) == _settled(d.get("mapping"))
                return dict(d, class_flow=d["proc_def_id"] in classes, latest_version=before["version"] if before else None, same_as_latest=same,
                            name=str((d.get("mapping") or {}).get("name") or "").strip() or bpmn_import.parse_bpmn(bpmn)["process"]["name"] or d["proc_def_id"])
            return {"drafts": [row(d) for d in store.drafts()], "versions": [dict(v, class_flow=v["id"] in classes) for v in store.versions()], "deployed": deployed,
                    "withdrawn": rt.repo.withdrawn_flows(rt.tenant_id)}
        return await run(work)

    def removed(rt, out: dict) -> None:
        """지운 학생 판본으로 끝난 처리 건 · 판본 노드를 그래프에서도 정리한다(그 자리에서 한 번, 남으면 반영 주기가 다시)."""
        for pid in out.get("projection_instances", []):
            rt._project({"proc_inst_id": pid})
        rt.cleanup_removed_definitions()

    @app.post("/api/flows/reset")
    async def flows_reset(req: ResetReq | None = None):
        rt = runtime()
        by = _who(rt, req.by if req else None)
        def work():
            deployed = {f["definition"]: f["name"] for f in flow_deploy.routes(rt)["flows"]}   # 경보 경로에 배포된 흐름(수업 흐름 포함)은 남긴다
            try:
                out = FlowStore(rt.repo, rt.tenant_id).reset(keep=set(deployed))
            except FlowBusy as e:
                raise HTTPException(409, {"reason": str(e), "running": e.running}) from None
            removed(rt, out)
            out["kept"] = [deployed[d] for d in out["kept"]]        # 학생이 읽을 흐름 이름(W3-17 — 정의 id 목록이 아니라)
            audit("-", by, "FLOWS_RESET", {k: v for k, v in out.items() if k != "projection_instances"})
            return {k: v for k, v in out.items() if k != "projection_instances"}
        return await run(work)

    @app.delete("/api/flows/{def_id}")
    async def flows_delete(def_id: str, by: str = ""):
        rt = runtime()
        who = _who(rt, by)
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            classes = class_flows(rt)
            if store.is_protected(def_id) or def_id in classes:
                name = classes.get(def_id) or (rt.repo.get_proc_def(def_id, rt.tenant_id) or {}).get("name") or def_id
                raise HTTPException(409, {"reason": f"{josa(f'「{name}」', '은')} 기본 제공 흐름이라 지울 수 없습니다"})
            if not store.get_draft(def_id) and not store.versions(def_id):
                raise HTTPException(404, {"reason": "지울 흐름이 없습니다. 목록을 새로 고치세요"})
            # [기준으로 되돌리기](flows_reset)의 keep 과 같은 기준: 경보 경로에 배포된 흐름은 지우지 않는다.
            # 지우면 경보가 조용히 기준 흐름으로 돌아가고 그 흐름의 시나리오 버튼이 '배포되어 있지 않습니다'로 멈춘다.
            deployed = next((f for f in flow_deploy.routes(rt)["flows"] if f["definition"] == def_id), None)
            if deployed is not None:
                alerts = " · ".join(flow_deploy.alert_name(p) for p in deployed["patterns"])
                name = deployed.get("name") or def_id
                raise HTTPException(409, {"reason": f"{josa(f'「{name}」', '은')} 경보에 배포한 흐름이라 지우지 않았습니다(판본 {deployed.get('version')}{', ' + alerts if alerts else ''}). "
                                                    "먼저 [경보에서 내리기]로 내린 뒤 지우세요",
                                          "deployed": deployed, "withdraw": True})
            try:
                out = store.reset(def_id)
            except FlowBusy as e:
                raise HTTPException(409, {"reason": str(e), "running": e.running}) from None
            removed(rt, out)
            out["projection_pending"] = sum(bool(rt.repo.projection_status(rt.tenant_id, pid)["pending"]) for pid in out.get("projection_instances", []))
            out.pop("projection_instances", None)
            out.pop("kept", None)
            audit("-", who, "FLOW_DELETED", {"definition_id": def_id, **out})
            return {"definition_id": def_id, **out}
        return await run(work)

    @app.get("/api/flows/{def_id}")
    async def flows_get(def_id: str):
        rt = runtime()
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            draft = draft_of(store, def_id)
            return view(rt, store, catalog_of(rt), def_id, draft, draft.get("mapping") or {}, picture=True)
        return await run(work)

    @app.put("/api/flows/{def_id}/mapping")
    async def flows_mapping(def_id: str, req: MappingReq):
        rt = runtime()
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            draft = draft_of(store, def_id)
            editable(rt, store, def_id)
            if not isinstance(req.mapping, dict):
                raise HTTPException(400, {"reason": "저장할 단계 설정이 없습니다. 화면을 새로 고친 뒤 다시 하세요"})
            mapping = mapping_of(req, draft)
            draft["updated_at"] = store.save_mapping(def_id, mapping)
            return view(rt, store, catalog_of(rt), def_id, draft, mapping)
        return await run(work)

    @app.post("/api/flows/{def_id}/check")
    async def flows_check(def_id: str, req: MappingReq):
        rt = runtime()
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            draft = draft_of(store, def_id)
            return view(rt, store, catalog_of(rt), def_id, draft, mapping_of(req, draft), bootstrap=req.class_flow)
        return await run(work)

    @app.post("/api/flows/{def_id}/register", status_code=201)
    async def flows_register(def_id: str, req: MappingReq):
        rt = runtime()
        who = BOOTSTRAP_ACTOR if req.class_flow else _who(rt, req.by)
        def work():
            store = FlowStore(rt.repo, rt.tenant_id)
            draft = draft_of(store, def_id)
            mapping = mapping_of(req, draft)
            # 2026-10-25 수업 한 바퀴: 수업 흐름(강사 배포)의 [매핑 열기] → [판본 등록]이 통과해 강사 흐름에 학생 판본이 쌓였다(배포만 막혔다)
            classes = class_flows(rt)
            if not req.class_flow:
                editable(rt, store, def_id)
            if isinstance(req.mapping, dict):
                store.save_mapping(def_id, mapping)
            cat = catalog_of(rt)
            parsed = bpmn_import.parse_bpmn(draft["bpmn"])
            result = bpmn_import.check(parsed, mapping, ctx_for(rt, store, cat, def_id, draft, classes))
            if not result["ok"]:
                first = result["problems"][0]
                where = first.get("where") or {}
                at = f"{where.get('kind_label', '')} 「{where['name']}」" if where.get("name") else where.get("kind_label", "")
                raise HTTPException(400, {"reason": f"고칠 곳이 {len(result['problems'])}개 있어 등록하지 않았습니다. {at + ': ' if at else ''}{first['reason']}",
                                          "problems": result["problems"]})
            try:
                raw = store.register(result["definition"], draft["bpmn"], draft.get("file_name"))
            except ValueError as e:
                raise HTTPException(409, {"reason": str(e)}) from None
            audit("-", who, "FLOW_REGISTERED", {"definition": def_id, "version": raw["version"], "file": draft.get("file_name"),
                                                "origin": "user", "class_flow": bool(req.class_flow)})
            return {"definition_id": def_id, "version": raw["version"], "name": raw.get("processDefinitionName"), "origin": "user",
                    "deployed": False, "start": (mapping.get("start") or {}).get("kind"), "definition": raw}
        return await run(work)

    @app.post("/api/flows/{def_id}/withdraw")
    async def flows_withdraw(def_id: str, req: WithdrawReq):
        rt = runtime()
        by = _who(rt, req.by)
        def work():
            try:
                return flow_deploy.withdraw(rt, def_id, by, req.reason)
            except ValueError as e:
                raise HTTPException(409, {"reason": str(e)}) from None
        return await run(work)

    @app.get("/api/flows/{def_id}/versions/{version}/bpmn")
    async def flows_bpmn(def_id: str, version: str):
        rt = runtime()
        def work():
            xml = FlowStore(rt.repo, rt.tenant_id).bpmn_of(def_id, version)
            if not xml and rt.repo.get_proc_def(def_id, rt.tenant_id, version=version) is None:
                raise HTTPException(404, {"reason": f"판본 {version}{particle(version, '이')} 없습니다. 목록을 새로 고치세요"})
            return xml
        xml = await run(work)
        if not xml:      # 판본은 있는데 그림이 없다(그림 파일 없이 정의로만 등록된 흐름) — 오류가 아니라 「내용 없음」이다. 화면은 정의에서 그림을 만든다
            return Response(status_code=204)
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in f"{def_id}-v{version}")
        return Response(content=xml, media_type="application/xml",
                        headers={"Content-Disposition": f'attachment; filename="{safe}.bpmn"'})
