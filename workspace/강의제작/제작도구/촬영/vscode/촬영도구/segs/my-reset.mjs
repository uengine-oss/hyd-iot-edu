// 통합 7-5(가져가는 스킬, 내 것으로)의 녹화 밖 상태 맞춤 — CODEX_HOME=<학생 역 계정 폴더> ./run.sh reset my-reset.mjs. 7-4를 다 찍은 실습 폴더와 넣은 스킬을 그대로 이어 쓴다. 하는 일과 까닭은 personal7.mjs 머리말.
import {next7} from './personal7.mjs';
await next7('sk', {넣은스킬: true, top: ['make-document/design.json']});
