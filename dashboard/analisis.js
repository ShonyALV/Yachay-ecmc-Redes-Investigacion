// Cálculos del dashboard que dependen de los filtros (cuartil, afiliación Yachay, área).
// Reproducen en el navegador la lógica de src/graphs.py y src/robustness.py sobre el
// subconjunto de obras filtrado. Funciones puras: se pueden probar con Node.
(function(root){
"use strict";

const CUARTILES = ["Q1","Q2","Q3","Q4","SC"];

const TIPOS = {art: ["Artículo","Artículo de revisión"], cap: ["Capítulo","Libro"], acta: ["Acta de congreso"]};

// Filtro f = {qs:Set de cuartiles | null, yach:"all"|"si"|"no", tipo:"all"|"art"|"cap"|"acta", anios:[desde, hasta] | null}
function pasaObra(o, f){
  if(f.qs && !f.qs.has(o.q)) return false;
  if(f.anios && (o.y < f.anios[0] || o.y > f.anios[1])) return false;
  if(f.tipo && f.tipo !== "all" && !TIPOS[f.tipo].includes(o.t)) return false;
  return true;
}
function pasaPar(yflag, f){ return f.yach === "si" ? yflag === 1 : f.yach === "no" ? yflag === 0 : true; }

// Afiliación de una obra respecto a un grupo de docentes (Set; null = toda la Escuela):
// 1 si al menos uno de ellos la firma con afiliación Yachay Tech.
function yachayObra(o, ids){ return o.d.some(([did, y]) => (!ids || ids.has(did)) && y === 1) ? 1 : 0; }

// Obras (únicas) del grupo `ids` que cumplen el filtro; la afiliación se evalúa a nivel de obra.
function obrasFiltradas(obras, f, ids){
  return obras.filter(o => pasaObra(o, f) && o.d.some(([did]) => !ids || ids.has(did)) && pasaPar(yachayObra(o, ids), f));
}

// Pares docente–obra que pasan el filtro, agrupados por docente: Map(id -> [obra,...]).
// Aquí la afiliación es la del propio docente en esa obra (para construir las redes).
function obrasPorDocente(obras, f, ids){
  const m = new Map();
  obras.forEach(o => { if(!pasaObra(o, f)) return;
    o.d.forEach(([did, y]) => { if((ids && !ids.has(did)) || !pasaPar(y, f)) return;
      if(!m.has(did)) m.set(did, []); m.get(did).push(o); }); });
  return m;
}

// ---------- grafos ----------
// G1 temático: TF-IDF (tf sublineal, idf suavizado, norma L2, como sklearn) + coseno + kNN simétrico.
function grafoTematico(porDoc, ids, k = 5, umbral = 0.05){
  const vocab = new Map(), counts = ids.map(id => {
    const c = new Map();
    (porDoc.get(id) || []).forEach(o => o.k.forEach(t => { c.set(t, (c.get(t) || 0) + 1); if(!vocab.has(t)) vocab.set(t, 0); }));
    return c; });
  counts.forEach(c => c.forEach((_, t) => vocab.set(t, vocab.get(t) + 1)));
  const n = ids.length;
  const vecs = counts.map(c => {
    const v = new Map(); let nn = 0;
    c.forEach((tf, t) => { const w = (1 + Math.log(tf)) * (Math.log((1 + n) / (1 + vocab.get(t))) + 1); v.set(t, w); nn += w * w; });
    nn = Math.sqrt(nn) || 1; v.forEach((w, t) => v.set(t, w / nn)); return v; });
  const S = ids.map(() => new Float64Array(n));
  for(let i = 0; i < n; i++) for(let j = i + 1; j < n; j++){
    let s = 0; const [a, b] = vecs[i].size < vecs[j].size ? [vecs[i], vecs[j]] : [vecs[j], vecs[i]];
    a.forEach((w, t) => { const u = b.get(t); if(u) s += w * u; });
    S[i][j] = S[j][i] = s;
  }
  const edges = new Map();
  for(let i = 0; i < n; i++){
    // orden estable como np.argsort(-S[i]) (quicksort no es estable; desempate por índice)
    const ord = [...Array(n).keys()].filter(j => j !== i).sort((a, b) => S[i][b] - S[i][a] || a - b).slice(0, k);
    ord.forEach(j => { if(S[i][j] >= umbral && S[i][j] > 0){
      const key = i < j ? `${i}|${j}` : `${j}|${i}`;
      edges.set(key, {s: ids[Math.min(i, j)], t: ids[Math.max(i, j)], w: S[i][j], dist: 1 - S[i][j] + 1e-6}); } });
  }
  return {nodes: ids.slice(), edges: [...edges.values()]};
}

// Coautoría interna: arista si comparten al menos una obra filtrada (ambos con el par válido); peso = n.º de obras.
function grafoCoautoria(porDoc, ids){
  const idset = new Set(ids), byObra = new Map();
  ids.forEach(id => (porDoc.get(id) || []).forEach(o => { if(!byObra.has(o.id)) byObra.set(o.id, []); byObra.get(o.id).push(id); }));
  const w = new Map();
  byObra.forEach(ds => { ds = [...new Set(ds)].filter(d => idset.has(d)).sort();
    for(let i = 0; i < ds.length; i++) for(let j = i + 1; j < ds.length; j++){ const key = ds[i] + "|" + ds[j]; w.set(key, (w.get(key) || 0) + 1); } });
  return {nodes: ids.slice(), edges: [...w].map(([key, p]) => { const [s, t] = key.split("|"); return {s, t, w: p, dist: 1 / p}; })};
}

function adyacencia(nodes, edges){
  const adj = new Map(nodes.map(id => [id, []]));
  edges.forEach(e => { if(adj.has(e.s) && adj.has(e.t)){ adj.get(e.s).push([e.t, e.dist]); adj.get(e.t).push([e.s, e.dist]); } });
  return adj;
}

// Betweenness de Brandes (no dirigido, normalizado como networkx). weighted: usa e.dist.
function betweenness(adj, weighted){
  const V = [...adj.keys()], n = V.length, C = new Map(V.map(v => [v, 0]));
  V.forEach(s => {
    const S = [], P = new Map(V.map(v => [v, []])), sigma = new Map(V.map(v => [v, 0])), dist = new Map();
    sigma.set(s, 1); dist.set(s, 0);
    if(!weighted){
      const Q = [s];
      for(let qi = 0; qi < Q.length; qi++){ const v = Q[qi]; S.push(v);
        adj.get(v).forEach(([w]) => {
          if(!dist.has(w)){ dist.set(w, dist.get(v) + 1); Q.push(w); }
          if(dist.get(w) === dist.get(v) + 1){ sigma.set(w, sigma.get(w) + sigma.get(v)); P.get(w).push(v); } }); }
    } else {
      // Dijkstra con cola simple (n pequeño)
      const seen = new Map([[s, 0]]), done = new Set();
      while(true){
        let v = null, dv = Infinity; seen.forEach((d, u) => { if(!done.has(u) && d < dv){ dv = d; v = u; } });
        if(v === null) break; done.add(v); S.push(v); dist.set(v, dv);
        adj.get(v).forEach(([w, ew]) => { const vw = dv + ew;
          if(done.has(w)) return;
          if(!seen.has(w) || vw < seen.get(w) - 1e-12){ seen.set(w, vw); sigma.set(w, sigma.get(v)); P.set(w, [v]); }
          else if(Math.abs(vw - seen.get(w)) <= 1e-12){ sigma.set(w, sigma.get(w) + sigma.get(v)); P.get(w).push(v); } });
      }
    }
    const delta = new Map(V.map(v => [v, 0]));
    while(S.length){ const w = S.pop();
      P.get(w).forEach(v => delta.set(v, delta.get(v) + sigma.get(v) / sigma.get(w) * (1 + delta.get(w))));
      if(w !== s) C.set(w, C.get(w) + delta.get(w)); }
  });
  const scale = n > 2 ? 1 / ((n - 1) * (n - 2)) : 1; // (suma sobre ambos sentidos)/2 · 2/((n-1)(n-2))
  C.forEach((v, k) => C.set(k, v * scale));
  return C;
}

function componentes(adj, vivos){
  const seen = new Set(), comps = [];
  vivos.forEach(s => { if(seen.has(s)) return; const c = [s]; seen.add(s);
    for(let i = 0; i < c.length; i++) adj.get(c[i]).forEach(([w]) => { if(vivos.has(w) && !seen.has(w)){ seen.add(w); c.push(w); } });
    comps.push(c); });
  return comps.sort((a, b) => b.length - a.length);
}

// Ataque con recálculo: elimina en cada paso el nodo de mayor betweenness (desempate: id menor),
// hasta que no queden aristas. Devuelve los pasos con el estado de la red tras cada eliminación.
function ataque(G, est){
  const weighted = est === "betweenness_pond", n0 = G.nodes.length;
  const vivos = new Set(G.nodes), full = adyacencia(G.nodes, G.edges);
  const sub = () => { const a = new Map(); vivos.forEach(v => a.set(v, full.get(v).filter(([w]) => vivos.has(w)))); return a; };
  const estado = a => { const cs = componentes(a, vivos);
    return {cg: cs.length ? cs[0].length : 0, comps: cs.length, aislados: cs.filter(c => c.length === 1).length, cgSet: new Set(cs[0] || [])}; };
  const pasos = [{paso: 0, id: null, btw: null, ...estado(sub())}];
  while(true){
    const a = sub();
    if(![...a.values()].some(l => l.length)) break;
    const c = betweenness(a, weighted);
    let best = null; [...c.keys()].sort().forEach(u => { if(best === null || c.get(u) > c.get(best) + 1e-12) best = u; });
    vivos.delete(best);
    pasos.push({paso: pasos.length, id: best, btw: c.get(best), ...estado(sub())});
  }
  return {n0, pasos, adj: full};
}

const API = {CUARTILES, TIPOS, pasaObra, pasaPar, yachayObra, obrasFiltradas, obrasPorDocente, grafoTematico, grafoCoautoria, adyacencia, betweenness, componentes, ataque};
if(typeof module !== "undefined" && module.exports) module.exports = API; else root.ECMC_AN = API;
})(typeof window !== "undefined" ? window : this);
