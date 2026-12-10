// 실전반 4회차 VS Code 1편 덧붙임(처음 보는 매뉴얼에도 통하나 — 합성/실전_04_05덧): 녹화 밖 상태 맞춤 — 통합반 편(LABS.ie) 녹화가 끝난 그 촬영 폴더에 실전반 덧붙임 ZIP을 겹쳐 푼다(녹화하지 않는다).
// 부르기: 통합반 편 마지막 구간을 찍은 뒤 같은 녹화 브라우저에서 XE_ADDON=<ingest-extract-lab_실전반덧붙임.zip> ./run.sh reset xe-reset.mjs
//   (덧붙임 ZIP 자리는 산출물 실전반 실습 04회차 덧붙임 또는 build_session4_labs --dest 사본의 덧붙임/ — 녹화할 판은 부르는 사람이 고른다. 하는 일과 멈추는 때는 ingest4.mjs unpackAddon4 머리말)
const {unpackAddon4} = await import('./ingest4.mjs');
await unpackAddon4('ie', 'XE_ADDON', 'xe');
