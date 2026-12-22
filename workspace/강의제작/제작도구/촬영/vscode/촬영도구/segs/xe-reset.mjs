// 실전반 4회차 VS Code 1편 추가 단계(처음 보는 매뉴얼에도 통하나 — 합성/실전_04_04덧): 녹화 밖 상태 맞춤 — 통합반 편(LABS.ie) 녹화가 ie0908까지 끝난 그 촬영 폴더에 실전반 몫(LABS.ie.plus — extra/ · 규칙 파일 · 추가 단계에서만 치는 명령)을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합반 영상의 그 자리에 이 편을 끼운 한 영상이라(대본 제작 확인용), 이 편은 그 통합반 화면에서 잇고 학생은 이 편 1장에서 extra를 처음 연다.
// 부르기: 통합반 ie-10f(ie0908까지) · ie-11a · ie-11b(ie0905 · ie0906 — 통합반에만 드는 정리와 끝말) · VS Code 2의 ib-01a(ib0101 — 이 폴더 결과 화면 그대로)를 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xe-reset.mjs
// 하는 일과 멈추는 때는 ingest4.mjs overlayExtra4 머리말.
const {overlayExtra4} = await import('./ingest4.mjs');
await overlayExtra4('ie', 'xe');
