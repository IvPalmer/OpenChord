// A ordem acompanha o fechamento físico do gabinete, do fundo às capas.
const OpenChordMontagem = (() => {
  const PASSOS = [
    { id: 'casco', pecas: ['casco', 'porcas_fundo'] },
    { id: 'energia', pecas: ['usbc_painel', 'mhcd42', 'lipo', 'chave'] },
    { id: 'som', pecas: ['tda1308', 'pcm5102', 'mux', 'jack_audio', 'jack_midi'] },
    { id: 'cerebro', pecas: ['parafusos_devkit', 'devkit'] },
    { id: 'controles', pecas: ['placa_teclas', 'quadro_teclas', 'chaves_teclas', 'parafusos_bloco', 'porcas_tampa', 'ky040', 'alto_falante', 'funcao_1', 'funcao_2', 'funcao_3', 'oled', 'ky023'] },
    { id: 'tampa', pecas: ['tampa', 'parafusos_tampa'] },
    { id: 'teclas', pecas: ['tecla_1', 'tecla_2', 'tecla_3', 'tecla_4', 'tecla_5', 'tecla_6', 'tecla_7', 'knob_encoder'] },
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
  const CENAS = [
    { id: 'inicio', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 35 },
    { id: 'por-dentro', pecas: [], aberto: 1, casco: .15, azimute: 28, elevacao: 32 },
    { id: 'cerebro', pecas: ['devkit', 'parafusos_devkit'], aberto: 1, casco: .15, azimute: 38, elevacao: 40 },
    { id: 'som', pecas: ['pcm5102', 'tda1308', 'alto_falante', 'jack_audio', 'jack_midi'], aberto: 1, casco: .15, azimute: -25, elevacao: 38 },
    { id: 'energia', pecas: ['lipo', 'mhcd42', 'usbc_painel', 'chave'], aberto: 1, casco: .15, azimute: -38, elevacao: 35 },
    { id: 'controles', pecas: ['tecla_1', 'tecla_2', 'tecla_3', 'tecla_4', 'tecla_5', 'tecla_6', 'tecla_7', 'chaves_teclas', 'placa_teclas', 'quadro_teclas', 'ky023', 'ky040', 'knob_encoder', 'oled', 'funcao_1', 'funcao_2', 'funcao_3', 'mux'], aberto: 1, casco: .15, azimute: 20, elevacao: 50 },
    { id: 'tocar', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 35 },
  ];
  const ETIQUETAS = {
    devkit: 'ESP32-P4 · Waveshare DEV-KIT', parafusos_devkit: 'Fixação M2',
    pcm5102: 'PCM5102 · DAC', tda1308: 'TDA1308 · fone', alto_falante: 'Alto-falante', jack_audio: 'Saída de áudio', jack_midi: 'Saída MIDI',
    lipo: 'Bateria LiPo', mhcd42: 'MH-CD42 · carga', usbc_painel: 'Entrada USB-C', chave: 'Liga/desliga',
    chaves_teclas: 'Chaves MX', placa_teclas: 'Placa perfurada', quadro_teclas: 'Placa das chaves',
    ky023: 'Joystick KY-023', ky040: 'Encoder KY-040', knob_encoder: 'Knob impresso', oled: 'Tela OLED', mux: 'Multiplexador',
    funcao_1: 'HOLD', funcao_2: 'SOM', funcao_3: 'MODO',
  };
  for (let i = 1; i <= 7; i++) ETIQUETAS[`tecla_${i}`] = `Capa impressa · grau ${i}`;
  function interpolar(posicao) {
    const p = Math.max(0, Math.min(CENAS.length - 1, posicao));
    const i = Math.min(CENAS.length - 2, Math.floor(p)), a = CENAS[i], b = CENAS[i + 1];
    const t = p - i, u = t * t * (3 - 2 * t);
    const estado = { id: u < .5 ? a.id : b.id, foco: {} };
    for (const k of ['aberto', 'casco', 'azimute', 'elevacao']) estado[k] = a[k] + (b[k] - a[k]) * u;
    for (const nome of PASSOS.flatMap((p) => p.pecas)) {
      const peso = (c) => !c.pecas.length || c.pecas.includes(nome) ? 1 : .2;
      estado.foco[nome] = peso(a) + (peso(b) - peso(a)) * u;
    }
    return estado;
  }
  const explosao = (t, e) => Math.max(1 - t, e);
  return { PASSOS, explodir, linhaDoTempo, controle, explosao, CENAS, ETIQUETAS, interpolar };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordMontagem;
