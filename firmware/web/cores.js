// Cores do aparelho no simulador: a mensagem que o visualizador 3D manda e a tinta legível sobre
// cada cor. Funções puras; o build_page.py embute este arquivo antes do app.js, e o make test o
// testa com o Node (firmware/tests/test_cores.js).
const OpenChordCores = (() => {
  const HEX = /^#[0-9a-fA-F]{6}$/;
  const cor = (v) => typeof v === 'string' && HEX.test(v);

  // {tipo: "openchord.cores", tampa, laterais, botoes: [HOLD, SOM, MODO]}, todos "#rrggbb" e todos
  // opcionais. Devolve só os campos presentes e válidos (botoes: exatamente 3 cores); campo inválido
  // fica de fora. Sem nenhum campo válido, ou com outro tipo, devolve null: a mensagem é ignorada.
  // {tipo: "openchord.cores", padrao: true} ("Cores do modelo" no visualizador) devolve {padrao: true}:
  // voltar às cores do style.css. Ele vale sozinho; as cores da mesma mensagem são ignoradas.
  function validar(m) {
    if (!m || typeof m !== 'object' || m.tipo !== 'openchord.cores') return null;
    if (m.padrao === true) return { padrao: true };
    const ok = {};
    if (cor(m.tampa)) ok.tampa = m.tampa;
    if (cor(m.laterais)) ok.laterais = m.laterais;
    if (Array.isArray(m.botoes) && m.botoes.length === 3 && m.botoes.every(cor)) ok.botoes = m.botoes.slice();
    return Object.keys(ok).length ? ok : null;
  }

  // Preto ou branco, o que tiver mais contraste com a cor "#rrggbb" (luminância relativa do WCAG).
  function tinta(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const v = parseInt(hex.slice(i, i + 2), 16) / 255;
      return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    return (L + 0.05) / 0.05 >= 1.05 / (L + 0.05) ? '#000000' : '#ffffff';
  }

  return { validar, tinta };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordCores;
