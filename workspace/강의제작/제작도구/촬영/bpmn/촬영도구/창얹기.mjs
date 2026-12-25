// 살아 있는 그림판 위에 창 하나(메모장 사진 같은 것)를 얹는다. 층.mjs의 사진은 화면을 통째로 덮으므로, 그림을 보면서 메모를 볼 때 쓴다.
//   await 창얹기(g, '통합_10_06/메모.png', { x: 1090, y: 150 })   사진/ 아래 길 · 프레임 px 자리(창 그림의 크기 그대로)
//   await 창걷기(g)
// 얹은 창 안의 자리를 두를 때는 { 프레임: { x: 창 x + 안쪽 x, … } }로 준다.
import fs from 'node:fs/promises';
export async function 창얹기(g, 길, { x, y }) {
  g.손.걷기('창'); await g.층.글상자끄기();      // 층의 바탕(#hyd-layer)이 없으면 이것이 만든다
  const src = 'data:image/png;base64,' + (await fs.readFile(g.파일('../사진/' + 길))).toString('base64');
  await g.손.진짜.evaluate(async ([src, x, y]) => {
    const k = innerWidth / 1920, r = document.getElementById('hyd-layer'); r.querySelector('#hyd-win')?.remove(); const i = new Image(); i.src = src; await i.decode();
    i.id = 'hyd-win'; i.style.cssText = `position:absolute;left:${x * k}px;top:${y * k}px;width:${i.naturalWidth * k}px;height:auto;z-index:2;border-radius:${8 * k}px;box-shadow:0 ${10 * k}px ${40 * k}px rgba(20,30,50,.32)`; r.append(i); i.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200 });
  }, [src, x, y]);
}
export const 창걷기 = g => { g.손.걷기('창'); return g.손.진짜.evaluate(() => { document.getElementById('hyd-win')?.remove(); return true; }); };
