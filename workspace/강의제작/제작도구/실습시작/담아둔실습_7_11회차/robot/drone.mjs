// 가상 드론(Crazyflie 2, 27g)이 정한 곳을 차례로 난다. node 받기.mjs 뒤 node drone.mjs  (물리: MuJoCo. 화면 없이 되는지만 본 시험이다)
// 로봇 개는 이미 배운 걷는 두뇌를 받아 쓰지만 드론에는 그런 것이 없어, 몸을 기울여 가는 조종기를 여기 직접 짰다.
import load from '@mujoco/mujoco'; import fs from 'node:fs';
// 모양 파일(mesh)은 빼고 물리만 쓴다. 몸을 비트는 힘의 한계가 모델에 -0.00001로 적혀 있어 그대로는 자세를 못 잡고 떨어진다 — 100배로 키운다
const 비트는힘 = process.env.GEAR || '-0.001';
const xml = fs.readFileSync(new URL('./cf2/cf2.xml', import.meta.url), 'utf8')
  .replace(/<geom[^>]*\bmesh="[^"]*"[^>]*\/>/g, '').replace(/<mesh\b[^>]*\/>/g, '').replace(/\s(meshdir|texturedir|assetdir)="[^"]*"/g, '')
  .replaceAll('-0.00001', 비트는힘).replace('<worldbody>', '<worldbody><geom type="plane" size="20 20 .1"/>');
const mj = await load(), m = (mj.MjModel.from_xml_string ?? mj.MjModel.loadFromXML).call(mj.MjModel, xml), d = new mj.MjData(m); mj.mj_forward(m, d);
const g = 9.81, dt = m.opt.timestep, I = m.body_inertia.slice(3, 6); let 무게 = 0; for (let i = 0; i < m.nbody; i++) 무게 += m.body_mass[i];
const 안으로 = (v, 한계) => Math.max(-한계, Math.min(한계, v));
const 기울기 = ([w, x, y, z]) => [Math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)), Math.asin(안으로(2 * (w * y - z * x), 1)), Math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))];

/** (x, y, 높이)로 정한 초 동안 난다. 가고 싶은 쪽으로 몸을 기울이고, 기운 만큼 더 세게 띄운다. */
function 날기(tx, ty, tz, 초) {
  for (let k = Math.round(초 / dt); k > 0; k--) {
    const p = d.qpos, v = d.qvel, [구르기, 숙이기, 돌기] = 기울기(p.slice(3, 7));
    const ax = 안으로(1.2 * (tx - p[0]) - 1.8 * v[0], 3), ay = 안으로(1.2 * (ty - p[1]) - 1.8 * v[1], 3), az = 안으로(6 * (tz - p[2]) - 4 * v[2], 5);
    const 힘 = [무게 * (g + az) / (Math.cos(구르기) * Math.cos(숙이기)), I[0] * (220 * (-ay / g - 구르기) - 30 * v[3]), I[1] * (220 * (ax / g - 숙이기) - 30 * v[4]), I[2] * (-40 * 돌기 - 12 * v[5])];
    for (let i = 0; i < 4; i++) { const 기어 = m.actuator_gear.slice(i * 6, i * 6 + 6).find(z => z !== 0); d.ctrl[i] = Math.max(m.actuator_ctrlrange[i * 2], Math.min(m.actuator_ctrlrange[i * 2 + 1], 힘[i] / 기어)) }
    mj.mj_step(m, d);
  }
  return [d.qpos[0], d.qpos[1], d.qpos[2]];
}

let 빗나감 = 0;
for (const [이름, x, y, z, 초] of [['이륙 1m', 0, 0, 1, 4], ['앞으로 2m', 2, 0, 1, 6], ['왼쪽 1m, 높이 1.5m', 2, 1, 1.5, 6], ['제자리로', 0, 0, 1, 7], ['착륙', 0, 0, .05, 4]]) {
  const p = 날기(x, y, z, 초), 멀기 = Math.hypot(p[0] - x, p[1] - y, p[2] - z); if (!(멀기 < .05)) 빗나감++;
  console.log(이름, '→', `x=${p[0].toFixed(2)} y=${p[1].toFixed(2)} 높이=${p[2].toFixed(2)}`, 멀기 < .05 ? '맞음' : `빗나감 ${멀기.toFixed(2)}m`);
}
process.exit(빗나감 ? 1 : 0);
