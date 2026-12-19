// 통합 7회차 VS Code 2편(보고서 에이전트): 녹화 밖 상태 맞춤 — ./run.sh reset rp-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 까닭은 personal7.mjs 머리말.
import {reset7} from './personal7.mjs';
await reset7('rp', {logins: ['google'], top: ['app/features/google_login.json', 'app/features/report_agent/agent.json']});
