// A ordem acompanha o fechamento físico do gabinete, do fundo às capas.
const OpenChordMontagem = (() => {
  const PASSOS = [
    { id: 'casco', titulo: 'O casco', texto: 'O casco impresso abriga as torres para os parafusos M2 e as aberturas das portas.', pecas: ['casco', 'porcas_fundo'] },
    { id: 'energia', titulo: 'Energia', texto: 'A entrada USB-C, o MH-CD42, a LiPo e a chave ficam no fundo do gabinete.', pecas: ['usbc_painel', 'mhcd42', 'lipo', 'chave'] },
    { id: 'som', titulo: 'O caminho do som', texto: 'O PCM5102 e o TDA1308 dividem o fundo com o multiplexador e os jacks de áudio e MIDI.', pecas: ['tda1308', 'pcm5102', 'mux', 'jack_audio', 'jack_midi'] },
    { id: 'cerebro', titulo: 'ESP32-P4', texto: 'A DEV-KIT da Waveshare roda o firmware: o mesmo núcleo que alimenta o simulador web.', pecas: ['parafusos_devkit', 'devkit'] },
    { id: 'controles', titulo: 'Os controles', texto: 'O bloco de teclas, o encoder, o alto-falante, as funções e a OLED se unem à tampa antes do fechamento.', pecas: ['placa_teclas', 'quadro_teclas', 'chaves_teclas', 'parafusos_bloco', 'porcas_tampa', 'ky040', 'alto_falante', 'funcao_1', 'funcao_2', 'funcao_3', 'oled', 'ky023'] },
    { id: 'tampa', titulo: 'Fechar a tampa', texto: 'Quatro parafusos M2 prendem a tampa aos cantos do casco.', pecas: ['tampa', 'parafusos_tampa'] },
    { id: 'teclas', titulo: 'O último encaixe', texto: 'As sete capas entram nas hastes das chaves, e o knob encaixa no eixo do encoder.', pecas: ['tecla_1', 'tecla_2', 'tecla_3', 'tecla_4', 'tecla_5', 'tecla_6', 'tecla_7', 'knob_encoder'] },
  ];
  function explodir(objeto, passoIndex) {
    if (objeto.nome === 'casco') return [0, 0, 0];
    const centro = [143.78 / 2, 116.91 / 2];
    const c = objeto.caixa;
    return [0, 1].map((i) => c ? .15 * ((c[i] + c[i + 3]) / 2 - centro[i]) : 0).concat(16 + 18 * passoIndex);
  }
  function linhaDoTempo(p, n, sobreposicao = 3) {
    const janela = Math.max(1, Math.min(n, sobreposicao));
    return Array.from({ length: n }, (_, i) => {
      if (p <= 0) return 0;
      if (p >= 1) return 1;
      const t = Math.max(0, Math.min(1, (p * (n - 1 + janela) - i) / janela));
      return t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
    });
  }
  function controle(nome) {
    let m = /^tecla_([1-7])$/.exec(nome);
    if (m) return { t: 'key', i: +m[1] - 1 };
    m = /^funcao_([1-3])$/.exec(nome);
    if (m) return { t: 'fn', i: +m[1] - 1 };
    if (nome === 'knob_encoder' || nome === 'ky040') return { t: 'enc' };
    if (nome === 'ky023') return { t: 'joy' };
    return null;
  }
  const explosao = (t, e) => Math.max(1 - t, e);
  return { PASSOS, explodir, linhaDoTempo, controle, explosao };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordMontagem;
