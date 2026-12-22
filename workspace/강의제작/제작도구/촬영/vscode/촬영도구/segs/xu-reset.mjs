// 실전반 4회차 VS Code 3편 추가 단계(폐기된 문서 빼기 — 합성/실전_04_07덧): 녹화 밖 상태 맞춤 — 통합반 편(LABS.iu) 녹화가 iu0804까지 끝난 그 촬영 폴더에 실전반 몫(LABS.iu.plus — extra/ · 규칙 파일 · 추가 단계에서만 치는 명령)을 얹는다(녹화하지 않는다).
// 실전반 영상은 통합반 영상의 그 자리에 이 편을 끼운 한 영상이라(대본 제작 확인용), 이 편은 그 통합반 화면에서 잇고 학생은 이 편 1장에서 extra를 처음 연다.
// 부르기: 통합반 iu-08c(iu0804까지) · iu-09a · iu-09b(iu1001 · iu1003 — 통합반에만 드는 정리와 끝말)를 찍은 뒤 같은 녹화 브라우저에서 ./run.sh reset xu-reset.mjs
// 하는 일과 멈추는 때는 ingest4.mjs overlayExtra4 머리말.
const {overlayExtra4} = await import('./ingest4.mjs');
await overlayExtra4('iu', 'xu');
