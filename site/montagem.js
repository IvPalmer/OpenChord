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
    { id: 'inicio', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 82 },
    { id: 'por-dentro', pecas: [], aberto: 1, casco: .18, azimute: 28, elevacao: 32 },
    { id: 'cerebro', pecas: ['devkit', 'parafusos_devkit'], aberto: 1, casco: .18, azimute: 38, elevacao: 40 },
    { id: 'som', pecas: ['pcm5102', 'tda1308', 'alto_falante', 'jack_audio', 'jack_midi'], aberto: 1, casco: .18, azimute: -25, elevacao: 38 },
    { id: 'energia', pecas: ['lipo', 'mhcd42', 'usbc_painel', 'chave'], aberto: 1, casco: .18, azimute: -38, elevacao: 35 },
    { id: 'controles', pecas: ['tecla_1', 'tecla_2', 'tecla_3', 'tecla_4', 'tecla_5', 'tecla_6', 'tecla_7', 'chaves_teclas', 'placa_teclas', 'quadro_teclas', 'ky023', 'ky040', 'knob_encoder', 'oled', 'funcao_1', 'funcao_2', 'funcao_3', 'mux'], aberto: 1, casco: .18, azimute: 20, elevacao: 50 },
    { id: 'tocar', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 82 },
  ];
  const ETIQUETAS = {
    devkit: 'ESP32-P4 · Waveshare DEV-KIT',
    pcm5102: 'PCM5102 · DAC', tda1308: 'TDA1308 · fone', alto_falante: 'Alto-falante', jack_audio: 'Saída de áudio', jack_midi: 'Saída MIDI',
    lipo: 'Bateria LiPo', mhcd42: 'MH-CD42 · carga', usbc_painel: 'Entrada USB-C', chave: 'Liga/desliga',
    tecla_4: '7 capas impressas, uma por grau', chaves_teclas: 'Chaves MX', ky023: 'Joystick KY-023', ky040: 'Encoder KY-040 e knob', oled: 'Tela OLED', funcao_2: 'HOLD, SOM e MODO', mux: 'Multiplexador',
  };
  function etiquetas(id, celular = false) {
    const cena = CENAS.find((c) => c.id === id);
    return Object.keys(ETIQUETAS).filter((nome) => cena?.pecas.includes(nome)).slice(0, celular ? 5 : 7);
  }
  // Ajusta a largura projetada real, sem a margem extra da caixa simétrica.
  function enquadrar(pontos, tangente, aspecto, largura, altura = Infinity) {
    function limites(distancia) {
      const xs = pontos.map(([x, , z]) => x / ((distancia - z) * tangente * aspecto));
      const ys = pontos.map(([, y, z]) => y / ((distancia - z) * tangente));
      return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
    }
    let minimo = Math.max(...pontos.map((p) => p[2])) + 1, maximo = minimo + 1;
    const cabe = (d) => { const b = limites(d); return b.x1 - b.x0 <= 2 * largura && b.y1 - b.y0 <= 2 * altura; };
    while (!cabe(maximo)) maximo *= 2;
    for (let i = 0; i < 40; i++) { const meio = (minimo + maximo) / 2; if (cabe(meio)) maximo = meio; else minimo = meio; }
    return { distancia: maximo, ...limites(maximo) };
  }
  function interpolar(posicao) {
    const p = Math.max(0, Math.min(CENAS.length - 1, posicao));
    const i = Math.min(CENAS.length - 2, Math.floor(p)), a = CENAS[i], b = CENAS[i + 1];
    const t = p - i, u = t * t * (3 - 2 * t);
    const estado = { id: u < .5 ? a.id : b.id, foco: {}, indice: i, mistura: u };
    for (const k of ['aberto', 'casco', 'azimute', 'elevacao']) estado[k] = a[k] + (b[k] - a[k]) * u;
    for (const nome of PASSOS.flatMap((p) => p.pecas)) {
      const peso = (c) => !c.pecas.length || c.pecas.includes(nome) ? 1 : .3;
      estado.foco[nome] = peso(a) + (peso(b) - peso(a)) * u;
    }
    return estado;
  }
  const explosao = (t, e) => Math.max(1 - t, e);
  return { PASSOS, explodir, linhaDoTempo, controle, explosao, CENAS, ETIQUETAS, interpolar, etiquetas, enquadrar };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordMontagem;
