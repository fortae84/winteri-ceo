  // ---core start (DOM 도 WebGL 도 쓰지 않는 물리부 — 검증 스크립트가 떼어 내 node 로 돌린다)
  // 가락 하나의 몸 좌표: y 가 길이(−1~1), +z 가 배(평평한 쪽)의 바깥, −z 가 둥근 등. 원점은 무게중심이라 배의 면은 z = BZ 에 있다.
  // + − × ÷ 와 sqrt 만 쓴다(IEEE 754 라 어느 브라우저에서나 같은 값이 나온다). sin·cos 는 브라우저마다 끝자리가 달라 넣지 않는다.
  const RM = .215, RE = .182, BZ = .087, G = 46, HZ = 300, REC = 3;
  const radius = (y) => RM - (RM - RE) * y * y;
  const prng = (a) => () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const qmul = (a, b) => [a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2], a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0]];
  const qn = (q) => { const l = 1 / Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]); return [q[0] * l, q[1] * l, q[2] * l, q[3] * l]; };
  // 회전 행렬 — 행 우선. 몸 → 멍석: v = M·p
  const qmat = (q, m) => { const [w, x, y, z] = q; m[0] = 1 - 2 * (y * y + z * z); m[1] = 2 * (x * y - w * z); m[2] = 2 * (x * z + w * y); m[3] = 2 * (x * y + w * z); m[4] = 1 - 2 * (x * x + z * z); m[5] = 2 * (y * z - w * x); m[6] = 2 * (x * z - w * y); m[7] = 2 * (y * z + w * x); m[8] = 1 - 2 * (x * x + y * y); return m; };
  const II = [1 / .336, 1 / .0135, 1 / .343];          // 관성의 역수(질량 1): 길이축으로는 가볍게 구른다
  // 겉면의 점: 아홉 자리마다 배의 두 모서리·배 가운데·등의 다섯 점
  const PTS = []; for (let i = 0; i < 9; i++) { const y = -1 + i / 4, r = radius(y), k = .70710678; [[-1, 0], [1, 0], [0, 0], [0, -1], [k, -k], [-k, -k], [.92387953, -.38268343], [-.92387953, -.38268343]].forEach(([x, z]) => PTS.push([x * r, y, z * r + BZ])); }
  // 점 p(몸 좌표)가 가락 안으로 들어간 깊이(음수면 안). 가장 가까운 면의 바깥 방향을 n 에 적는다
  const inside = (x, y, z, n) => {
    const zz = z - BZ, ay = y < 0 ? -y : y; if (ay >= 1.2 || zz > .3) return 1;
    const r = radius(ay > 1 ? 1 : ay), q = Math.sqrt(x * x + zz * zz), a = zz, b = q - r, c = ay - 1;
    if (a >= b && a >= c) { if (n) { n[0] = 0; n[1] = 0; n[2] = 1; } return a; }
    if (b >= c) { if (n) { const i = q > 1e-9 ? 1 / q : 0; n[0] = x * i; n[1] = 0; n[2] = zz * i; } return b; }
    if (n) { n[0] = 0; n[1] = y < 0 ? -1 : 1; n[2] = 0; } return c;
  };
  // 두 가락 사이의 틈 — 겉면의 점을 서로의 몸 안에 넣어 본다. 음수면 그만큼 파고든 것
  const gapOf = (p, m, P, M) => {
    let g = 9; const dx = p[0] - P[0], dy = p[1] - P[1], dz = p[2] - P[2];
    if (dx * dx + dy * dy + dz * dz > 5.6) return 9;
    for (let s = 0; s < 2; s++) { const a = s ? P : p, A = s ? M : m, b = s ? p : P, B = s ? m : M;
      for (const t of PTS) { const x = A[0] * t[0] + A[1] * t[1] + A[2] * t[2] + a[0] - b[0], y = A[3] * t[0] + A[4] * t[1] + A[5] * t[2] + a[1] - b[1], z = A[6] * t[0] + A[7] * t[1] + A[8] * t[2] + a[2] - b[2];
        const d = inside(B[0] * x + B[3] * y + B[6] * z, B[1] * x + B[4] * y + B[7] * z, B[2] * x + B[5] * y + B[8] * z); if (d < g) g = d; } }
    return g;
  };
  // 손에 쥔 모양과 던지는 힘 — 씨앗 하나가 던지기 하나다. 세기 k: 0 살살 · 1 보통 · 2 힘껏
  const HAND = [0, -1.55, .95];
  const launch = (seed, k) => {
    const r = prng(seed * 3 + k), u = (a, b) => a + (b - a) * r(), sg = () => (r() < .5 ? -1 : 1), S = [];
    for (let i = 0; i < 4; i++) {
      const lx = i & 1 ? 1 : -1, lz = i & 2 ? 1 : -1;
      // 길이축이 가로로 눕게(z 로 90도 안팎) 쥐고, 저마다 다른 쪽을 보게 굴려 둔다
      let q = qn([1, u(-.07, .07), u(-.07, .07), sg() * u(.72, 1.38)]); const h = u(-1, 1), v = sg() * Math.sqrt(1 - h * h); q = qn(qmul(q, [h, 0, v, 0]));
      const spin = sg() * u(5, 13), tum = u(.4, 3.6) * sg(), ty = u(-5, 5);
      S.push({ p: [HAND[0] + u(-.12, .12), HAND[1] + lx * .3, HAND[2] + lz * .3], q, v: [u(-1.1, 1.1), 2.3 + lx * 1.0 + u(-.4, .4), [9, 11.4, 13.6][k] + lz * .7 + u(-.4, .4)],
        wb: [tum * .35, spin, 0], w0: [ty * .3, 0, tum] });
    }
    return S;
  };
  // 던지기 하나를 끝까지 굴린다. 돌려주는 것: 자세 기록(f, 1/100초마다), 멈춘 때, 부딪힌 소리, 끝에 배가 위인지(up)와 잘 놓였는지(ok)
  const simulate = (seed, k) => {
    const S = launch(seed, k), dt = 1 / HZ, F = [], hits = [], N = [0, 0, 0], C = [], Q = new Array(9), O = [0, 0, 0];
    let quiet = 0, step = 0, deep = 0, apex = 0; const turn = [0, 0, 0, 0];
    S.forEach((b) => { b.m = qmat(b.q, []); const m = b.m, w = b.wb; b.w = [0, 1, 2].map((i) => m[i * 3] * w[0] + m[i * 3 + 1] * w[1] + m[i * 3 + 2] * w[2] + b.w0[i]); });
    let first = 9; for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) first = Math.min(first, gapOf(S[i].p, S[i].m, S[j].p, S[j].m));   // 쥔 채로 이미 겹쳐 있으면 쓰지 않는다
    const rec = () => { for (const b of S) F.push(b.p[0], b.p[1], b.p[2], b.q[0], b.q[1], b.q[2], b.q[3]); };
    const inv = (b, x, y, z, o) => { const m = b.m, a = (m[0] * x + m[3] * y + m[6] * z) * II[0], c = (m[1] * x + m[4] * y + m[7] * z) * II[1], d = (m[2] * x + m[5] * y + m[8] * z) * II[2]; o[0] = m[0] * a + m[1] * c + m[2] * d; o[1] = m[3] * a + m[4] * c + m[5] * d; o[2] = m[6] * a + m[7] * c + m[8] * d; };
    const T0 = [0, 0, 0];
    // 닿은 자리 하나 — a 를 n 쪽으로 민다. b 가 없으면 멍석
    const add = (a, b, x, y, z, nx, ny, nz, pen) => {
      const c = { a, b, r: [x - a.p[0], y - a.p[1], z - a.p[2]], R: b ? [x - b.p[0], y - b.p[1], z - b.p[2]] : null, d: [], pen };
      let ux = ny * 0 - nz * 1, uy = nz * 0 - nx * 0, uz = nx * 1 - ny * 0;                 // n × (0,1,0)
      let l = Math.sqrt(ux * ux + uy * uy + uz * uz); if (l < .3) { ux = 0; uy = nz; uz = -ny; l = Math.sqrt(uy * uy + uz * uz); }
      ux /= l; uy /= l; uz /= l; const D = [[nx, ny, nz], [ux, uy, uz], [ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux]];
      for (const d of D) {
        const e = { n: d, ia: [0, 0, 0], ib: null, k: 0, j: 0, t: 0 }, r = c.r; let kk = 1;
        const cx = r[1] * d[2] - r[2] * d[1], cy = r[2] * d[0] - r[0] * d[2], cz = r[0] * d[1] - r[1] * d[0]; e.ca = [cx, cy, cz]; inv(a, cx, cy, cz, e.ia); kk += cx * e.ia[0] + cy * e.ia[1] + cz * e.ia[2];
        if (b) { const q = c.R, X = q[1] * d[2] - q[2] * d[1], Y = q[2] * d[0] - q[0] * d[2], Z = q[0] * d[1] - q[1] * d[0]; e.cb = [X, Y, Z]; e.ib = [0, 0, 0]; inv(b, X, Y, Z, e.ib); kk += 1 + X * e.ib[0] + Y * e.ib[1] + Z * e.ib[2]; }
        e.k = 1 / kk; c.d.push(e);
      }
      const v = rel(c, c.d[0]); c.v0 = v;
      c.d[0].t = v < -1.1 ? -v * (b ? .3 : .2) : pen < 0 ? pen * HZ : Math.min(3, Math.max(0, pen - .002) * .2 * HZ);
      C.push(c);
    };
    const rel = (c, e) => { const a = c.a, n = e.n, r = e.ca; let v = a.v[0] * n[0] + a.v[1] * n[1] + a.v[2] * n[2] + a.w[0] * r[0] + a.w[1] * r[1] + a.w[2] * r[2]; if (c.b) { const b = c.b, q = e.cb; v -= b.v[0] * n[0] + b.v[1] * n[1] + b.v[2] * n[2] + b.w[0] * q[0] + b.w[1] * q[1] + b.w[2] * q[2]; } return v; };
    const push = (c, e, j) => { const a = c.a, n = e.n; for (let i = 0; i < 3; i++) { a.v[i] += n[i] * j; a.w[i] += e.ia[i] * j; } if (c.b) { const b = c.b; for (let i = 0; i < 3; i++) { b.v[i] -= n[i] * j; b.w[i] -= e.ib[i] * j; } } };
    rec();
    for (; step < HZ * 5; step++) {
      C.length = 0;
      for (const b of S) { b.v[2] -= G * dt; b.on = 0; }
      for (const b of S) {                                                              // 멍석
        if (b.p[2] > 1.1) continue; const m = b.m, dx = -m[6], dz = -m[8], l = Math.sqrt(dx * dx + dz * dz);
        for (let i = -2; i <= 2; i++) { const y = i / 2, r = radius(y);
          for (let s = i & 1 ? 2 : 0; s < 3; s++) { let x, z; if (s < 2) { x = s ? r : -r; z = BZ; } else { if (dz >= 0 || l < 1e-6) continue; x = r * dx / l; z = BZ + r * dz / l; }
            const h = m[6] * x + m[7] * y + m[8] * z + b.p[2]; const rx = m[0] * x + m[1] * y + m[2] * z, ry = m[3] * x + m[4] * y + m[5] * z; if (h + (b.v[2] + b.w[0] * ry - b.w[1] * rx) * dt < 0 && h < .1) { add(b, null, rx + b.p[0], ry + b.p[1], 0, 0, 0, 1, -h); b.on++; if (-h > deep) deep = -h; } } }
      }
      for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {                          // 가락끼리: i 의 점이 j 안에 들어갔는지
        if (i === j) continue; const a = S[i], b = S[j], ex = a.p[0] - b.p[0], ey = a.p[1] - b.p[1], ez = a.p[2] - b.p[2]; if (ex * ex + ey * ey + ez * ez > 4.9) continue;
        const A = a.m, B = b.m; let n1 = null, n2 = null;
        for (let r = 0; r < 3; r++) { for (let c = 0; c < 3; c++) Q[r * 3 + c] = B[r] * A[c] + B[r + 3] * A[c + 3] + B[r + 6] * A[c + 6]; O[r] = B[r] * ex + B[r + 3] * ey + B[r + 6] * ez; }   // a 의 몸 → b 의 몸
        for (let g = 0; g < 9; g++) {
          const y = -1 + g / 4, X = Q[1] * y + O[0], Y = Q[4] * y + O[1], Z = Q[7] * y + O[2]; if (X * X + Z * Z > .3 || Y > 1.25 || Y < -1.25) continue;
          for (let k = g * 8; k < g * 8 + 8; k++) { const t = PTS[k], x = Q[0] * t[0] + Q[2] * t[2] + X, yy = Q[3] * t[0] + Q[5] * t[2] + Y, z = Q[6] * t[0] + Q[8] * t[2] + Z, d = inside(x, yy, z, N);
            if (d < .012 && (!n1 || d < n1[0] || !n2 || d < n2[0])) { const h = [d, B[0] * x + B[1] * yy + B[2] * z + b.p[0], B[3] * x + B[4] * yy + B[5] * z + b.p[1], B[6] * x + B[7] * yy + B[8] * z + b.p[2], B[0] * N[0] + B[1] * N[1] + B[2] * N[2], B[3] * N[0] + B[4] * N[1] + B[5] * N[2], B[6] * N[0] + B[7] * N[1] + B[8] * N[2]]; if (!n1 || d < n1[0]) { n2 = n1; n1 = h; } else n2 = h; } }
        }
        for (const h of [n1, n2]) if (h) { add(a, b, h[1], h[2], h[3], h[4], h[5], h[6], -h[0]); if (-h[0] > deep) deep = -h[0]; }
      }
      for (let it = 0; it < 8; it++) for (const c of C) {
        const e = c.d[0]; let j = e.j + (e.t - rel(c, e)) * e.k; if (j < 0) j = 0; push(c, e, j - e.j); e.j = j;
        const mu = (c.b ? .3 : .52) * j; for (let q = 1; q < 3; q++) { const f = c.d[q]; let g = f.j - rel(c, f) * f.k; if (g > mu) g = mu; else if (g < -mu) g = -mu; push(c, f, g - f.j); f.j = g; }
      }
      for (const c of C) if (c.v0 < -2 && c.d[0].j > .12 && hits.length < 60) { const t = step / HZ, h = hits[hits.length - 1]; if (!h || t - h[0] > .022) hits.push([t, Math.min(1, -c.v0 / 13), c.b ? 1 : 0]); }
      let sp = 0;
      for (let i = 0; i < 4; i++) {
        const b = S[i], w = b.w, m = b.m;
        if (b.on) { const wa = Math.sqrt(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]), va = Math.sqrt(b.v[0] * b.v[0] + b.v[1] * b.v[1] + b.v[2] * b.v[2]), e = Math.max(0, 1 - (1.8 + 1.2 / (va + .02)) * dt), al = (w[0] * m[1] + w[1] * m[4] + w[2] * m[7]), g = Math.max(0, 1 - (2.4 + 5 / (wa + .05)) * dt), x = al * 3.4 * dt; for (let a = 0; a < 3; a++) { b.v[a] *= e; w[a] = w[a] * g - m[a * 3 + 1] * x; } }   // 짚이 붙잡는 힘
        for (let a = 0; a < 3; a++) b.p[a] += b.v[a] * dt;
        const wl = Math.sqrt(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]); turn[i] += wl * dt;
        const q = b.q, h = dt / 2, d = qmul([0, w[0], w[1], w[2]], q); b.q = qn([q[0] + d[0] * h, q[1] + d[1] * h, q[2] + d[2] * h, q[3] + d[3] * h]); qmat(b.q, m);
        const s = Math.sqrt(b.v[0] * b.v[0] + b.v[1] * b.v[1] + b.v[2] * b.v[2]) + wl * .22; if (s > sp) sp = s; if (b.p[2] > apex) apex = b.p[2];
      }
      if (step % REC === REC - 1) rec();
      quiet = sp < .05 ? quiet + 1 : 0; if (quiet > HZ * .12) break;
    }
    const up = S.map((b) => (b.m[8] > 0 ? 1 : 0)); let gap = 9, flat = 1, far = 0;
    for (let i = 0; i < 4; i++) { flat = Math.min(flat, Math.abs(S[i].m[8])); for (const e of [-1, 1]) { far = Math.max(far, Math.abs(S[i].p[0] + S[i].m[1] * e) / 2.7, Math.abs(S[i].p[1] + S[i].m[4] * e) / 2); } for (let j = i + 1; j < 4; j++) gap = Math.min(gap, gapOf(S[i].p, S[i].m, S[j].p, S[j].m)); }
    const lean = Math.max(...S.map((b) => Math.abs(b.m[7])));
    return { f: new Float32Array(F), n: F.length / 28, t: step / HZ, hits, up, gap, first, flat, lean, far, deep, apex, turn, done: quiet > HZ * .12, ok: quiet > HZ * .12 && gap > .05 && flat > .985 && lean < .04 && far < 1 };
  };
  // ---core end
