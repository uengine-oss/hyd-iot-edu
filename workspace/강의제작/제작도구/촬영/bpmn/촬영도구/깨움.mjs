// 녹화 브라우저가 화면을 빠짐없이 내보내게 한다. 모든 구간이 시작할 때 구간.mjs가 페이지에 넣는다.
// 왜: 크롬의 화면 녹화(Page.startScreencast)는 좁은 자리만 바뀌는 화면을 솎아 낸다. 토큰 하나가 가는 동안 1초에 다섯 장만 나왔고(11회차 02의 7절), 글상자가 서서히 나타나다 0.2초 만에 끝나면
//   마지막 장면이 오지 않아 흐린 채로 다음 움직임까지 서 있었다(여섯 편 — 완성본을 본 검토자가 찾음, 2026-12-26). 리허설 그림(스크린샷)에는 다 나타난 것으로 나와 보이지 않는다.
// 어떻게: 무엇이든 바뀌면(글 · 모양 · 굴리기 · 움직임) 그 뒤 0.35초 동안, 화면을 덮은 눈에 보이지 않는 얇은 층(검은 점이 1만큼 밝아진다)을 갱신마다 1px 움직인다. 그동안은 화면 전체가 바뀐 것이 되어 제 속도로 나온다.
//   끝없이 도는 움직임(기다림 표시)은 빼 둔다 — 그것만으로 늘 켜져 프레임이 쌓인다. 층은 html의 첫 아이로 한 번만 둔다(끝에 붙이면 층.mjs가 자기 층을 다시 옮기며 오른쪽 화면의 굴린 자리가 처음으로 돌아간다).
export const 깨움 = () => {
  if (window.__hydWake) return; window.__hydWake = true; let 층 = null, k = 0, 까지 = 0; const 더 = () => { 까지 = performance.now() + 350; };
  const 시작 = () => {
    층 = document.createElement('div'); 층.id = 'hyd-wake'; 층.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483646;background:rgba(255,255,255,.004);will-change:transform'; document.documentElement.prepend(층);
    new MutationObserver(L => { if (L.some(m => m.target !== 층)) 더(); }).observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true }); addEventListener('scroll', 더, true); 더();
    const 돌기 = () => { if (document.getAnimations().some(a => a.playState === 'running' && Number.isFinite(a.effect?.getComputedTiming().endTime))) 더(); if (performance.now() < 까지) 층.style.transform = `translateX(${(k ^= 1)}px)`; requestAnimationFrame(돌기); }; requestAnimationFrame(돌기);
  };
  document.body ? 시작() : addEventListener('DOMContentLoaded', 시작);
};
export async function 깨우기(p) { await p.addInitScript(깨움); await p.evaluate(깨움); }
