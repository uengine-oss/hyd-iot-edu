// 화살표가 지나는 길을 꺾이는 데마다 나눈 띠로 잰다. 꺾인 화살표를 상자 하나로 두르면 그 안의 다른 네모까지 감싸므로, 길만 칠할 때 쓴다(그림판 · 토큰 페이지 모두).
//   await g.강조({ 줄들: await 선길(g, 화살표id) }, 'band')
// 뿌리 = 그 css 안의 그림에서만 찾는다(포털처럼 숨은 그림이 함께 있는 페이지 — 포털화면.mjs의 화살표가 준다)
export async function 선길(g, id, 굵기 = 12, 뿌리 = '') {
  const L = await g.손.진짜.evaluate(([i, 반, 뿌리]) => {
    const q = [...document.querySelectorAll(`${뿌리} .djs-connection[data-element-id="${i}"] > .djs-visual path`)].find(x => !x.closest('defs') && x.getTotalLength() > 1); if (!q) return null;
    const m = q.getScreenCTM(), n = q.getTotalLength(), P = []; for (let t = 0; t <= n; t += 1.5) { const p = q.getPointAtLength(t); P.push([p.x * m.a + m.e, p.y * m.d + m.f]); }
    const 토막 = []; for (let k = 1; k < P.length; k++) { const 가로 = Math.abs(P[k][0] - P[k - 1][0]) >= Math.abs(P[k][1] - P[k - 1][1]), 끝 = 토막.at(-1); if (끝 && 끝.가로 === 가로) 끝.점.push(P[k]); else 토막.push({ 가로, 점: [P[k - 1], P[k]] }); }
    const 칸 = 토막.map(z => { const x = z.점.map(p => p[0]), y = z.점.map(p => p[1]); return { 가로: z.가로, x0: Math.min(...x), x1: Math.max(...x), y0: Math.min(...y), y1: Math.max(...y) }; }).filter(z => Math.max(z.x1 - z.x0, z.y1 - z.y0) > 8);
    // 가로 띠는 꺾이는 쪽으로 반 굵기만큼 늘려 모서리를 채우고, 세로 띠는 그만큼 짧게 해 겹쳐 칠하지 않는다
    return 칸.map((z, k) => { const 앞 = k > 0, 뒤 = k < 칸.length - 1; if (z.가로) { const 오른쪽으로 = !뒤 || 칸[k + 1].x0 >= (z.x0 + z.x1) / 2, 왼쪽꺾임 = 오른쪽으로 ? 앞 : 뒤, 오른꺾임 = 오른쪽으로 ? 뒤 : 앞, a = z.x0 - (왼쪽꺾임 ? 반 + 3 : 0), b = z.x1 + (오른꺾임 ? 반 + 3 : 0), y = (z.y0 + z.y1) / 2; return { x: a, y: y - 반, w: b - a, h: 반 * 2 }; }
      const 위꺾임 = (앞 && Math.abs(칸[k - 1].y0 - z.y0) < 9) || (뒤 && Math.abs(칸[k + 1].y0 - z.y0) < 9), 밑꺾임 = (앞 && Math.abs(칸[k - 1].y1 - z.y1) < 9) || (뒤 && Math.abs(칸[k + 1].y1 - z.y1) < 9), a = z.y0 + (위꺾임 ? 반 - 2 : 0), b = z.y1 - (밑꺾임 ? 반 - 2 : 0), x = (z.x0 + z.x1) / 2; return { x: x - 반, y: a, w: 반 * 2, h: b - a }; });
  }, [id, 굵기 / 2, 뿌리]);
  if (!L?.length) throw Error('화살표의 길을 재지 못했다 ' + id); return L;
}
