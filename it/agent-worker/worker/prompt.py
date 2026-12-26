"""Turning a work item into something worth handing an agent (process-gpt-cli-agent/core/prompt.py).

A CLI agent gets one prompt and whatever is on disk. Everything the product's orchestration would have injected as
context — who asked, what the form wants back, what the reviewer objected to — has to be said. The output contract gets
the most attention because it fails silently: an essay where the form wanted three fields is wrong in a way no exception
reports.
"""
from __future__ import annotations

import json
import re
from typing import Any

from hydcommon.process_contracts import DECISION_SUMMARY
from procsvc.engine import CONDITION_MARK, INPUT_MARK, query_parts
from procsvc.result_correction import instructions

def build(row: dict[str, Any], extras: dict[str, Any], *, workdir: str) -> str:
    """The prompt for one work item: 업무 · 지시사항(입력 [InputData] 포함) · 참여자 · 앞서 낸 결과 · 피드백 · 작업 공간 · 결과 제출 형식."""
    sections: list[str] = ["당신은 ProcessGPT 업무 프로세스의 담당 에이전트입니다. 아래 업무를 끝까지 수행하고, 마지막에 결과를 제시하세요. "
                           "진행 중에 남기는 설명과 마지막 메시지는 한국어로 쓰세요 — 포털 처리 과정에 그대로 보입니다. "
                           "설명 문장에는 노드 id(skill:… · cause:… 꼴) 대신 그 항목의 이름을 쓰세요. 결과 필드의 id 값은 형식대로 둡니다."]
    activity = (row.get("activity_name") or "").strip()
    query = (row.get("query") or "").strip()
    if activity:
        sections.append(f"## 업무\n{activity}")
    if query:
        sections.append(f"## 지시사항\n{query}")
    if extras.get("agent_instructions"):     # U2: the assigned agent's profile and skills (agents_store.AgentSettings.instructions)
        sections.append(str(extras["agent_instructions"]))
    participants = _participants(extras)
    if participants:
        sections.append(f"## 참여자\n{participants}")
    previous = _previous(row)
    if previous and rejected(row):
        sections.append("## 이 작업이 앞서 낸 결과(결과 검사가 돌려보냄)\n"
                        f"전체는 {PREVIOUS_RESULT_FILE} 에 있습니다. 그 파일을 결과 파일 자리로 옮긴 뒤 아래 피드백이 짚은 곳만 고치세요 — "
                        f"처음부터 다시 쓰면 고친 곳이 아닌 곳에 새 오류가 생깁니다.\n{previous}")
    elif previous:
        sections.append(f"## 이 작업이 앞서 낸 결과\n{previous}")
    feedback = (extras.get("summarized_feedback") or "").strip()
    if feedback:
        sections.append("## 이전 결과에 대한 피드백\n" f"{feedback}\n\n" "이 피드백을 반영해 결과를 수정하세요. 같은 결과를 반복하지 마세요.")
    sections.append("## 작업 공간\n" f"작업 디렉터리는 `{workdir}` 입니다. 산출 파일은 이 디렉터리 안에 만드세요. 이 디렉터리 밖에는 쓰지 마세요. "
                    "온톨로지 스키마 설명은 `context/schema_prompt.md`에 있습니다.")
    sections.append(FILE_READ_RULE)
    sections.append(output_contract(extras.get("form_fields")))
    contract_note = instructions(extras.get('form_contract'))
    if contract_note:
        sections.append('## 폼 계약 상세\n' + contract_note)
    if any(field.get('key') == 'decision_id' for field in field_list(extras.get('form_fields'))):
        sections.append('## 판단 등록의 생산 작업\n설비 고장·정비 판단은 submit_decision, 예비품 구매 판단은 submit_purchase를 사용합니다. '
                        '구매는 실제 ERP 부족부품 번호로 purchase_context와 evaluate_purchase를 조회하며 고장 원인·고장 유형을 만들어 넣지 마세요. '
                        '어느 판단 등록 도구든 호출 시 process_scope에 아래 객체를 그대로 전달하세요. '
                        '두 도구는 승인 대기 카드 등록만 하며 설비 명령·발주·입고를 실행하지 않습니다. '
                        '이 작업의 새 판단 ID만 출력하며 이전 작업/세대의 판단을 재사용하지 마세요. '
                        f'결과의 decision은 {DECISION_SUMMARY}.\n'
                        + json.dumps(extras.get('process_scope') or {}, ensure_ascii=False))
    sections.append("## 담당자에게 업무 정보 질문\n"
                    "필수 업무 정보가 없고 연결된 조회 도구로도 확인할 수 없으면 값을 지어내지 마세요. "
                    + HUMAN_QUESTION_SCOPE +
                    " 물을 때는 작업을 완료하는 대신 마지막 메시지에 다음 JSON 객체 하나만 내고 기다리세요: "
                    '{"__human_input__":{"question":"담당자가 답할 구체적인 질문","options":[]}}. '
                    "options에는 필요할 때 선택지 문자열을 넣습니다. 이 응답은 완료 결과가 아닙니다. "
                    "도구 접근 거절이나 설비 조치 승인 우회에는 쓰지 마세요. 답변은 실행 권한을 바꾸지 않습니다.")
    sections.append(LANGUAGE_RULE)
    return "\n\n".join(s for s in sections if s.strip())


# C3 (U1 남은 것 1): the agent's narration between tool calls streamed in English ("Next I'll look up …"). The rule now closes
# the prompt too, where the model reads it last, and names the narration explicitly.
LANGUAGE_RULE = ("## 언어\n도구 호출 사이의 진행 설명, 판단 이유, 마지막 메시지까지 모든 자연어 문장을 한국어로 쓰세요. "
                 "\"Next I'll …\", \"Let me …\" 같은 영어 문장을 쓰지 마세요. 코드 · 식별자 · SQL · 원문 인용만 원문 그대로 둡니다. "
                 "일정의 숫자 시각은 도구가 반환한 날짜·시간대까지 그대로 쓰세요(예: window.starts_at). "
                 "UTC/Z/오프셋을 지우거나 날짜·시간대를 추측하지 마세요. 정확한 시각을 확인하지 못하면 카드의 일정 이름으로 설명하세요.")

#: 「담당자에게 질문」과 「찾지 못했다고 끝내기」를 가르는 기준. 전에는 「필수 업무 정보가 없고 조회 도구로도 확인할 수 없으면 묻고 기다린다」뿐이라,
#: 지시가 찾으라고 한 사실을 도구에서 찾지 못한 것도 그 조건에 그대로 들어맞았다 — 같은 지시문에서 모델이 어느 날은 「답할 수 없음」으로 끝내고
#: 어느 날은 질문한 사람에게 「확인되는 자료를 알려 달라」고 되물으며 멈췄다(2026-11-23 수업 한 바퀴, 지식에 없는 것을 물은 질문 — 같은 질문의
#: 2026-11-01 저장 응답은 답할 수 없음). 담당자에게 묻는 것은 사람이 정하는 업무 입력이고, 작업이 밝혀야 할 사실이 자료에 없는 것은 그 작업의 결과다.
HUMAN_QUESTION_SCOPE = ("담당자에게 묻는 것은 그 정보가 담당자가 정하거나 알려 줘야 하는 업무 입력(어느 대상인지 · 범위 · 선택 · 기준처럼 이 작업을 "
                        "어떻게 할지를 정하는 값)일 때뿐입니다. 이 작업이 조회해서 밝혀야 하는 사실 자체(지시사항이 찾거나 답하라고 한 것)를 도구에서 "
                        "찾지 못했다면 담당자에게 되묻지 마세요 — 그것은 이 작업의 결과입니다. 지시사항과 결과 제출 형식이 정한 길(근거를 얻지 못했을 때 "
                        "쓰는 허용값, 없으면 보류 객체)로 무엇을 조회했고 왜 없는지를 적어 제출하세요.")

#: 이 작업이 앞서 낸 결과 파일 — runner 가 이 자리에 쓰고 지시문(FILE_READ_RULE · 교정 지시)이 이 이름을 가리킨다(G1-27 — 두 벌이던 경로)
PREVIOUS_RESULT_FILE = "context/previous-result.json"

FILE_READ_RULE = ("## 작업 파일 읽기\n작업 파일과 등록 스킬은 BOM 없는 UTF-8 원문입니다. "
                  "입력 데이터는 위 지시사항의 [InputData]에 있습니다. 작업 기록이 더 필요하면 기본 Read 도구로 context/task.json의 필요한 부분을 "
                  f"읽고, 이 작업이 앞서 낸 결과는 있을 때만 {PREVIOUS_RESULT_FILE} 에 있습니다. "
                  "결과 파일은 기본 Write 도구로 UTF-8 JSON을 쓰세요. Bash·PowerShell·Python 실행을 요구하지 마세요. "
                  "깨진 문자열을 추측해 복원하거나 원본 파일에 BOM을 붙여 고치지 마세요.")


def resume_prompt(answer: str, *, previous_summary: str = "", restarted: bool = False, process_scope: dict | None = None) -> str:
    """How to continue after a person answered (the product's hitl.plan_resume prompts).
    The answer puts the task back in the queue; the worker that picks it up claims it under a new consumer id, so the process_scope the
    session read in its first prompt is no longer the claim — a write tool (submit_decision) sent with it is refused with 409 '현재 판단
    작업의 유효한 worker claim이 필요합니다' (2026-10-23 검수 · 라이브 B). The resumed text carries this run's scope."""
    scope = ("\n\n## 이번 실행의 process_scope (앞서 읽은 값은 무효)\n작업을 다시 잡아 담당 표시(consumer)가 바뀌었습니다. 판단 등록 같은 쓰기 "
             "도구에는 앞 대화에서 읽은 process_scope 대신 아래 값을 그대로 넘기세요(context/task.json 에도 같은 값이 있습니다).\n"
             + json.dumps(process_scope, ensure_ascii=False)) if process_scope else ""
    if not restarted:
        return (f"담당자 응답: {answer}\n\n이 응답을 반영해 중단된 지점부터 작업을 계속하세요. 이미 완료한 작업은 다시 하지 마세요.{scope}"
                f"\n\n{FILE_READ_RULE}\n\n{LANGUAGE_RULE}")
    text = f"담당자 응답: {answer}\n"
    if previous_summary:
        text += f"\n## 이전 진행 요약\n{previous_summary}\n"
    return text + "\n위 맥락을 참고해 작업을 새로 진행하세요.\n\n" + FILE_READ_RULE + "\n\n" + LANGUAGE_RULE


def reword(raw: dict[tuple[str, str], list[str]], form_contract) -> str:
    """같은 세션에서 인계안의 글 몇 군데만 한 번 다시 받는 지시(runner._reword). raw: 표 · 열 이름이 남은 글의 자리와 그 글자(procsvc.handover.raw_words)."""
    shape: dict[str, Any] = {k: "…" for area, k in raw if not area}
    for area in dict.fromkeys(area for area, _ in raw if area):
        shape.setdefault("checks", []).append({"area": area, **{k: "…" for a, k in raw if a == area}})
    words = dict.fromkeys(word for found in raw.values() for word in found)
    return ("인계안을 잘 받았습니다. 사실과 근거는 받은 그대로 두고, 사람이 읽는 글 가운데 아래 꼴에 있는 것만 한 번 다시 받습니다. 그 글에 이런 글자가 남아 있어 읽는 사람이 알아듣지 못합니다: "
            + ", ".join(list(words)[:20]) + "\n\n다시 조회하거나 파일을 고치지 말고, 마지막 메시지에 아래 꼴을 채운 JSON 객체 하나만 내세요.\n"
            + json.dumps(shape, ensure_ascii=False) + "\n\n표 · 열 이름은 우리말로 풀거나 빼고, 「06:58 UTC」처럼 줄여 적은 시각은 도구가 준 글자 그대로(2026-03-03T17:10:07Z) 적습니다. "
            "다음 사람이 찾아볼 번호나 파일 이름, 스킬이 적으라고 한 이름이면 그대로 둡니다. 뜻과 숫자, 줄을 나눠 적은 것은 바꾸지 않습니다.\n\n"
            + instructions(form_contract) + "\n\n" + LANGUAGE_RULE)


def format_correction(reason: str, form_fields: Any, *, form_contract=None) -> str:
    """A086: the result had the right content but not the contract's shape (e.g. an array sent as a JSON string). Same session,
    the exact defect, no new queries — the product's validate → correct → recheck loop (bpmn-extractor process_validator)."""
    return (f"방금 제출한 결과가 출력 형식 검사에서 거절됐습니다: {reason}\n"
            "조회나 분석을 다시 하지 말고, 같은 내용을 아래 형식에 맞춰 다시 제출하세요. 배열 필드는 JSON 배열 그대로(문자열로 감싸지 않음), "
            "숫자는 숫자로 쓰세요. 문법 오류에 여러 구분 기호 위치가 제시되면 첫 위치만이 아니라 모두 확인하세요. 인용 원문·수치·절차를 바꾸어 문법 오류를 피하지 마세요. "
            "결과를 `output/result.json` 파일로 냈다면 그 파일을 고쳐 다시 쓰고 마지막 메시지에는 확인만 적으세요.\n\n"
            + output_contract(form_fields) + "\n\n" + instructions(form_contract) + "\n\n" + FILE_READ_RULE + "\n\n" + LANGUAGE_RULE)


#: 보류 판정 규칙(2026-10-25 수업 한 바퀴: 같은 진단 결과에 status 가 UNSUPPORTED · UNKNOWN 으로 갈리고, 학생 화면의 보류 사유에
#: diagnose · withheld=true · submit_decision 같은 도구 · 필드 이름이 그대로 나왔다). status 는 판단 엔진이 낸 값을 따르고, reason 은 사람 글로 쓴다.
DEFERRAL_RULE = ("status: 판단 엔진(진단 도구)이 근거 판정(evidence_status.status)을 냈으면 그 값을 그대로 씁니다. 그런 판정이 없을 때만 "
                 "조회 실패 · 결측은 UNKNOWN, 조회한 근거가 모두 조건에 맞지 않으면 UNSUPPORTED로 씁니다. "
                 "reason: 처리 건 화면에서 현장 담당자가 읽는 한국어 한두 문장입니다. 무엇이 없어서(예: 원인을 뒷받침하는 지식 · 센서 근거) 멈췄는지와 "
                 "담당자가 할 수 있는 일(예: 매뉴얼 지식을 적재한 뒤 다시 평가)을 씁니다. 도구 · 함수 · 필드 이름(diagnose, withheld, top_cause, "
                 "submit_decision 등)과 영문 상수 · JSON 값은 쓰지 않습니다. 실제 조회 결과는 evidence에 보존합니다.")


def output_contract(form_fields: Any) -> str:
    fields = field_list(form_fields)
    if not fields:
        return "## 결과 제출 형식\n작업을 마치면 마지막 메시지에 최종 결과 본문을 그대로 작성하세요."
    described = "\n".join(_describe(f) for f in fields)
    skeleton = json.dumps({f["key"]: "" for f in fields}, ensure_ascii=False, indent=2)
    lines = ["## 결과 제출 형식", "근거 부족으로 완료할 수 없으면 완료 폼 대신 보류 객체 하나를 제출하세요: "
             '{"__deferred__":{"status":"UNKNOWN 또는 UNSUPPORTED","reason":"현장 담당자가 읽을 보류 이유","evidence":{}}}. ' + DEFERRAL_RULE,
             "작업을 마치면 아래 JSON 객체 하나를 다음 두 방법 중 하나로 제출하세요. "
             "(a) 작업 디렉터리의 `output/result.json` 파일에 UTF-8 JSON으로 쓰고(현재 허용된 파일 쓰기 도구 사용), 마지막 메시지에는 "
             "파일을 썼다는 짧은 확인 한 줄만 적습니다(결과 JSON을 메시지에 되풀이하지 않음). 결과가 길면 반드시 이 방법을 씁니다. "
             "(b) 파일을 쓰지 않았다면 **마지막 메시지에 그 JSON 객체 하나만** 출력합니다. 설명 문장이나 코드펜스 밖 텍스트를 함께 쓰지 마세요. "
             "파일이 있으면 파일이 결과이고 메시지는 읽지 않습니다.",
             "", f"필드:\n{described}"]
    if any(f.get("choices") for f in fields):
        lines.append("선택지가 있는 필드는 **허용값 중 하나를 그대로** 쓰세요. 뜻이 같아 보이는 다른 표현('예', 'Y', 'true' 등)으로 바꾸지 마세요.")
    lines.append(f"\n형태:\n```json\n{skeleton}\n```")
    return "\n".join(lines)


def _describe(field: dict[str, Any]) -> str:
    line = f"- `{field['key']}`: {field.get('label') or field['key']}"
    if field.get("type"):
        line += f" (형식: {field['type']})"
    choices = field.get("choices") or []
    if choices:
        allowed = ", ".join(f"`{value}`" + (f"({label})" if label and label != value else "") for value, label in choices)
        line += f"\n  허용값(이 중 하나를 그대로): {allowed}"
    return line


def _choices(raw: Any) -> list[tuple[str, str]]:
    """select/radio fields list their allowed values as [{"<value>": "<label>"}] (form_def.fields_json), [{value,label}] or strings."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw.replace("'", '"'))
        except json.JSONDecodeError:
            return []
    if not isinstance(raw, list):
        return []
    out: list[tuple[str, str]] = []
    for item in raw:
        if isinstance(item, str):
            out.append((item, item))
        elif isinstance(item, dict):
            if "value" in item or "key" in item:
                value = item.get("value") or item.get("key")
                label = item.get("label") or item.get("text") or item.get("title") or ""
                if value is not None:
                    out.append((str(value), str(label)))
            else:
                out.extend((str(v), str(l)) for v, l in item.items())
    return [(v, l) for v, l in out if v]


def field_list(form_fields: Any) -> list[dict[str, Any]]:
    """Normalise the form definition, which arrives in more than one shape."""
    if isinstance(form_fields, str):
        try:
            form_fields = json.loads(form_fields)
        except json.JSONDecodeError:
            return []
    if isinstance(form_fields, dict):
        form_fields = form_fields.get("fields") or form_fields.get("properties") or []
    if not isinstance(form_fields, list):
        return []
    out = []
    for f in form_fields:
        if not isinstance(f, dict):
            continue
        key = f.get("key") or f.get("name") or f.get("id")
        if not key:
            continue
        out.append({"key": str(key), "label": f.get("label") or f.get("text") or f.get("title") or "", "type": f.get("type") or "",
                    "choices": _choices(f.get("items") or f.get("options"))})
    return out


def field_keys(form_fields: Any) -> list[str]:
    return [f["key"] for f in field_list(form_fields)]


def _participants(extras: dict[str, Any]) -> str:
    lines = []
    for user in extras.get("users") or []:
        name = user.get("name") or user.get("username") or ""
        if name:
            lines.append(f"- 담당자: {name}")
    for agent in extras.get("agents") or []:
        name = agent.get("name") or agent.get("username") or ""
        role = agent.get("role") or agent.get("goal") or ""
        if name:
            lines.append(f"- 에이전트: {name}{f' ({role})' if role else ''}")
    return "\n".join(lines)


INLINE_INPUT_LIMIT = 8000


INPUT_DIR = "context/input"
#: 지시의 [InputData] 에서 이보다 긴 글 값은 파일로 뺀다 — AI의 읽기 도구(Read)는 한 번에 약 2만 5천 토큰까지, 한 줄은 쪼개 읽지 못하고 2,000자를 넘는
#: 줄은 잘라 보인다. 처리 엔진은 입력 전체를 한 줄 JSON 으로 붙이므로(engine.reach — 학생 매뉴얼 1만 1천 자 + 지식 목록 = 한 줄 2만 9천 토큰), 그
#: 줄을 읽지 못한 AI가 같은 줄을 거듭 열다 한 번 실행의 호출 한도를 다 썼다(2026-11-23 실측 — 다른 설비 매뉴얼 추출의 교정 차례, 호출 48번).
LONG_INPUT_CHARS = 1500


def input_files(query: str) -> tuple[str, dict[str, str]]:
    """AI에게 보일 지시: [InputData] 의 긴 글 값(LONG_INPUT_CHARS 넘음)을 작업 폴더의 파일로 빼고 그 자리에 파일 경로를 적은 지시와
    {작업 폴더 상대 경로: 그 글}. 나머지 입력은 줄을 나눈 JSON 으로 싣는다. 파일 내용은 그 값 그대로다(원문 인용을 그대로 할 수 있다).
    [InputData] 가 없으면 그대로. 처리 건의 지시(작업 행 query)와 같은 요청 열쇠는 바꾸지 않는다 — AI에게 보이는 꼴만 바꾼다."""
    head, data, condition = query_parts(query)   # 처리 엔진이 붙인 꼴 — 못 읽으면 엔진 · 행이 깨진 것이라 그 자리를 대며 실패한다
    if data is None:
        return query, {}
    files: dict[str, str] = {}

    def walk(value, path):
        if isinstance(value, str) and len(value) > LONG_INPUT_CHARS:
            joined = '.'.join(path) or 'value'
            # 흐름 변수 이름은 한글도 된다(bpmn_import 의 isidentifier) — 글자를 지워 이름을 만들면 길이가 같은 한글 이름 둘(「본문」 · 「요약」)이
            # 같은 파일이 되어 뒤 값이 앞 값을 조용히 덮었다(2026-11-24 검토). 글자는 그대로 두고, 그래도 겹치면 번호를 붙인다
            stem = re.sub(r'[^\w.-]', '_', joined)
            rel = f"{INPUT_DIR}/{stem}.txt"
            n = 2
            while rel in files:
                rel, n = f"{INPUT_DIR}/{stem}-{n}.txt", n + 1
            files[rel] = value
            return f"[이 값은 파일 {rel} 에 있습니다 — {len(value):,}자, 이 값의 글 그대로(줄바꿈 포함). Read 도구로 나눠 읽으세요]"
        if isinstance(value, dict):
            return {k: walk(v, [*path, str(k)]) for k, v in value.items()}
        if isinstance(value, list):
            return [walk(v, [*path, str(i)]) for i, v in enumerate(value)]
        return value

    shown = walk(data, [])
    text = f"{head}\n\n{INPUT_MARK}\n{json.dumps(shown, ensure_ascii=False, indent=1)}"
    if condition is not None:      # 재작업 계획의 조건 값(엔진이 붙임)도 그대로 보인다
        text += f"\n\n{CONDITION_MARK}\n{json.dumps(condition, ensure_ascii=False, indent=1)}"
    return text, files


def _json(value):
    if isinstance(value, str) and value.strip().startswith("{"):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def rejected(row: dict[str, Any]) -> bool:
    """결과 검사가 돌려보낸 뒤의 차례인가 — 처리 엔진이 거부 사유를 피드백(kind validation)으로 남기고 낸 결과를 output 에서 draft 로 옮긴다
    (instances._return_for_correction)."""
    feedback = _json(row.get("feedback"))
    return isinstance(feedback, dict) and feedback.get("kind") == "validation" and not row.get("output") and bool(row.get("draft"))


def previous_result(row: dict[str, Any]):
    """이 작업이 앞서 낸 결과(재작업 · 사람 답 뒤 — 작업 행 output, 결과 검사가 돌려보낸 뒤 — 그 돌려보낸 결과 draft). 첫 실행이면 None.
    예전 이름 「입력 데이터」(context/input.json)는 실제 입력이 아니라 이 값(+ 진행 중 초안)이었고 첫 실행마다 null 파일을 읽게 했다(검진
    G1-27). 실제 입력은 지시(query)의 [InputData] 에 있다. 실행 세션 id(cliagents_session_id)는 결과가 아니라 뺀다.
    돌려보낸 차례: 처리 엔진은 낸 결과를 draft 로 옮기고 output 을 비운다 — 전에는 여기가 output 만 읽어 앞 결과 파일이 없었고, 교정 지시
    (「이전 proposal 을 고쳐」)를 받은 AI가 고칠 결과 없이 처음부터 다시 썼다(2026-11-23 실측: 다른 설비 매뉴얼 추출이 세 차례 모두 50 KB 를 새로
    써 인용 하나를 끝내 고치지 못하고 새 오류를 더했다 — 실제 AI 호출 61번)."""
    out = _json(row.get("draft") if rejected(row) else row.get("output"))
    if isinstance(out, dict):
        out = {k: v for k, v in out.items() if k != "cliagents_session_id"}
    return out or None


def _previous(row: dict[str, Any]) -> str:
    payload = previous_result(row)
    if not payload:
        return ""
    if not isinstance(payload, str):
        payload = json.dumps(payload, ensure_ascii=False, indent=2)
    if len(payload) > INLINE_INPUT_LIMIT:
        return (payload[:INLINE_INPUT_LIMIT] + f'\n…[잘림: {len(payload)-INLINE_INPUT_LIMIT}자 생략]\n'
                f'전체는 {PREVIOUS_RESULT_FILE} 에 있습니다. 피드백과 관련된 항목만 찾아 읽고 수정하세요. '
                '위 발췌는 잘린 데이터이며 완전한 JSON이 아닐 수 있습니다.')
    return payload
