// Acabamento visual local: não altera a geometria usada para fabricar as peças.
const OpenChordGeometria = (() => {
  function normais(posicoes, angulo = 35) {
    const faces = [], grupos = new Map(), saida = new Float32Array(posicoes.length);
    const chave = (i) => [0, 1, 2].map((k) => Math.round(posicoes[i + k] * 10000)).join(',');
    for (let i = 0; i < posicoes.length; i += 9) {
      const a = [0, 1, 2].map((k) => posicoes[i + 3 + k] - posicoes[i + k]);
      const b = [0, 1, 2].map((k) => posicoes[i + 6 + k] - posicoes[i + k]);
      const n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
      const tamanho = Math.hypot(...n) || 1;
      faces.push(n.map((v) => v / tamanho));
      for (let j = i; j < i + 9; j += 3) {
        const k = chave(j); if (!grupos.has(k)) grupos.set(k, new Set()); grupos.get(k).add(i / 9);
      }
    }
    const limite = Math.cos(angulo * Math.PI / 180);
    for (let i = 0; i < posicoes.length; i += 3) {
      const base = faces[Math.floor(i / 9)], soma = [0, 0, 0];
      for (const f of grupos.get(chave(i))) {
        const n = faces[f];
        if (n.reduce((s, v, k) => s + v * base[k], 0) >= limite) n.forEach((v, k) => soma[k] += v);
      }
      const tamanho = Math.hypot(...soma) || 1;
      saida.set(soma.map((v) => v / tamanho), i);
    }
    return saida;
  }
  function capa(posicoes) {
    // A capa do KY-023 tem 18 de altura (foto cotada da loja); abaixo dela ficam os potenciômetros, da mesma cor.
    const niveis = [...new Set(Array.from(posicoes).filter((_, i) => i % 3 === 2))].sort((a, b) => b - a);
    const topo = niveis[0], base = Math.min(...niveis.filter((z) => z >= topo - 18.05)), xs = [], ys = [];
    for (let i = 0; i < posicoes.length; i += 3) if (posicoes[i + 2] >= base) { xs.push(posicoes[i]); ys.push(posicoes[i + 1]); }
    return { base, topo, x: (Math.min(...xs) + Math.max(...xs)) / 2, y: (Math.min(...ys) + Math.max(...ys)) / 2, raio: (Math.max(...xs) - Math.min(...xs)) / 2 };
  }
  return { normais, capa };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordGeometria;
