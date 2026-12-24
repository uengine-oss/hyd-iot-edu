// 통합 7-1(퀴즈 에이전트)의 녹화 밖 상태 맞춤 — ./run.sh reset qz-reset.mjs (녹화 브라우저가 떠 있어야 한다 — ./run.sh up). 하는 일과 까닭은 personal7.mjs 머리말.
import {reset7} from './personal7.mjs';
await reset7('qz', {없어야: ['notion'], top: ['app/features/quiz_agent/instructions.md', 'app/features/quiz_agent/agent.json']});
