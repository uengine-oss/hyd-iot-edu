// 통합 7-2(회사원의 금요일, 오전)의 녹화 밖 상태 맞춤 — ./run.sh reset br-reset.mjs. 노션 로그인은 7-1에서 해 둔 것을 쓴다(대본 br0201). 하는 일과 까닭은 personal7.mjs 머리말.
import {reset7} from './personal7.mjs';
await reset7('br', {있어야: ['notion'], 없어야: ['google', 'google-setup'], top: ['app/features/google_login.json', 'app/features/contacts.json', 'app/features/office_agent/agent.json']});
