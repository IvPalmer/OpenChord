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
  function explodir(objeto) {
    return [0, 0, TRAJETORIAS[objeto.nome].z];
  }
  // As caixas vêm do CAD (ou do envelope local calculado pelo renderizador).
  function configurarExplosao(objetos) {
    const caixas = new Map(objetos.map(o => [o.nome, o.caixa]));
    const casco = caixas.get('casco');
    const pendentes = PASSOS.flatMap(p=>p.pecas).filter(n=>n!=='casco');
    const ordem = new Map(pendentes.map((n,i)=>[n,i]));
    const sobrepoeXY = (a,b) => a[0]<b[3] && a[3]>b[0] && a[1]<b[4] && a[4]>b[1];
    // A precedência física vence a ordem editorial quando um envelope agregado
    // (por exemplo, as porcas do fundo) atravessa vários andares do CAD.
    const abaixo = (a,b) => sobrepoeXY(a,b) && a[2]<b[2] && a[5]<b[5];
    const colocadas = [];
    while(pendentes.length) {
      const prontas = pendentes.filter(n=>!pendentes.some(m=>m!==n && abaixo(caixas.get(m),caixas.get(n))));
      prontas.sort((a,b)=>ordem.get(a)-ordem.get(b));
      const nome=prontas[0], c=caixas.get(nome);
      let fundo=casco[5]+12;
      const passo=PASSOS.findIndex(p=>p.pecas.includes(nome));
      // Mesmo sem sobreposição em XY, o próximo passo fica acima do anterior.
      for(const anterior of colocadas)if(PASSOS.findIndex(p=>p.pecas.includes(anterior))<passo) {
        const b=caixas.get(anterior);fundo=Math.max(fundo,b[5]+TRAJETORIAS[anterior].z+12);
      }
      for(const anterior of colocadas) {
        const b=caixas.get(anterior);
        if(sobrepoeXY(c,b))fundo=Math.max(fundo,b[5]+TRAJETORIAS[anterior].z+12);
      }
      TRAJETORIAS[nome].z=fundo-c[2];
      colocadas.push(nome);
      pendentes.splice(pendentes.indexOf(nome),1);
    }
    configurarFocos(objetos);
  }

  const DESLIZAMENTOS = {};
  function configurarFocos(objetos) {
    const abertas=objetos.map(o=>({nome:o.nome,c:o.caixa.map((v,i)=>v+(i%3===2?TRAJETORIAS[o.nome].z:0))}));
    for(const cena of CENAS.slice(2,6)) {
      const az=cena.azimute*Math.PI/180,el=cena.elevacao*Math.PI/180;
      const rx=Math.sin(el),rz=-Math.sin(az)*Math.cos(el);
      const extremos=c=>[rx*c[0]+Math.min(rz*c[2],rz*c[5]),rx*c[3]+Math.max(rz*c[2],rz*c[5])];
      const destinos=DESLIZAMENTOS[cena.id]={};
      for(const o of abertas.filter(o=>cena.pecas.includes(o.nome))) {
        const acima=abertas.filter(b=>b.nome!==o.nome && !cena.pecas.includes(b.nome) && b.c[2]>=o.c[5]);
        let distancia=Math.max(0,...acima.map(b=>(extremos(b.c)[1]-extremos(o.c)[0]+24)/rx));
        // Limita o curso pelo primeiro obstáculo no mesmo andar. A folga
        // vertical permanece intacta: o movimento lateral só ocorre aberto.
        for(const b of abertas)if(b.nome!==o.nome && o.c[1]<b.c[4] && o.c[4]>b.c[1] && o.c[2]<b.c[5] && o.c[5]>b.c[2] && b.c[0]>=o.c[3])
          distancia=Math.min(distancia,Math.max(0,b.c[0]-o.c[3]-2));
        destinos[o.nome]=distancia;
      }
    }
  }
  function poseCena(estado,nome,saida={}) {
    const fechando=estado.indice===5;
    const uFecho=unidade(estado.mistura*2);
    const abertura=fechando?1-unidade((estado.mistura-.5)*2):estado.aberto;
    posePeca(abertura,nome,false,saida);
    const a=CENAS[estado.indice],b=CENAS[estado.indice+1],u=estado.mistura;
    // Recolhe completamente antes de fechar; não há um segundo relógio.
    const x=id=>DESLIZAMENTOS[id]?.[nome]??0;
    saida.x=fechando?x(a.id)*(1-uFecho*uFecho*(3-2*uFecho)):estado.aberto===1?x(a.id)*(1-u)+x(b.id)*u:0;
    return saida;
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
    { id: 'inicio', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 90 },
    { id: 'por-dentro', pecas: PASSOS.flatMap(p=>p.pecas), aberto: 1, casco: .18, azimute: -40, elevacao: 25 },
    { id: 'cerebro', pecas: ['devkit', 'parafusos_devkit'], aberto: 1, casco: .18, azimute: 0, elevacao: 65 },
    { id: 'som', pecas: ['pcm5102', 'tda1308', 'alto_falante', 'jack_audio', 'jack_midi'], aberto: 1, casco: .18, azimute: 45, elevacao: 25 },
    { id: 'energia', pecas: ['lipo', 'mhcd42', 'usbc_painel', 'chave'], aberto: 1, casco: .18, azimute: -40, elevacao: 60 },
    { id: 'controles', pecas: ['tecla_1', 'tecla_2', 'tecla_3', 'tecla_4', 'tecla_5', 'tecla_6', 'tecla_7', 'chaves_teclas', 'placa_teclas', 'quadro_teclas', 'ky023', 'ky040', 'knob_encoder', 'oled', 'funcao_1', 'funcao_2', 'funcao_3', 'mux'], aberto: 1, casco: .18, azimute: 35, elevacao: 60 },
    { id: 'tocar', pecas: [], aberto: 0, casco: 1, azimute: 0, elevacao: 90 },
  ];
  const ETIQUETAS = {
    casco: 'enclosure', tampa: 'lid', placa_teclas: 'control board',
    devkit: 'ESP32-P4 · Waveshare DEV-KIT',
    pcm5102: 'PCM5102 · DAC', tda1308: 'TDA1308 · headphones', alto_falante: 'speaker', jack_audio: 'audio output', jack_midi: 'MIDI output',
    lipo: 'LiPo battery', mhcd42: 'MH-CD42 · charging', usbc_painel: 'USB-C input', chave: 'power switch',
    tecla_4: '7 printed caps, one per degree', chaves_teclas: 'MX switches', ky023: 'KY-023 joystick', ky040: 'KY-040 encoder and knob', oled: 'OLED screen', funcao_2: 'hold, sound and mode', mux: 'multiplexer',
  };
  const TRADUCOES = {
    'paralelo': 'parallel', 'lidio': 'Lydian', 'mixo': 'Mixolydian', 'dorico': 'Dorian', 'frigio': 'Phrygian', 'm harm': 'harmonic minor', 'filtro': 'filter',
    'clique (ao soltar): arma, fecha o loop, soma na trilha, toca; segurar 0,5 s: para': 'click (on release): arm, close loop, overdub, play; hold 0.5 s: stop',
    'clique: transporte do SEQ (em breve)': 'click: SEQ transport (coming soon)',
    'clique: STOP; com tecla: trava o acorde': 'click: STOP; with a key: latch chord',
    'toque: próximo modo; + girar: trilha do loop (T1–T4)': 'tap: next mode; + turn: loop track (T1–T4)',
    'toque: próximo modo; + girar: parâmetro do modo': 'tap: next mode; + turn: mode parameter',
  };
  const traduzir = (texto) => TRADUCOES[texto] ?? texto;
  function etiquetas(id, celular = false) {
    const cena = CENAS.find((c) => c.id === id);
    const nomes = id === 'por-dentro' ? ['casco', 'devkit', 'placa_teclas', 'tampa'] : Object.keys(ETIQUETAS).filter((nome) => nome !== 'placa_teclas' && cena?.pecas.includes(nome));
    return nomes.slice(0, celular ? 5 : 7);
  }
  function etiquetasDoEstado(estado, celular = false) {
    // O rótulo pertence ao conjunto aberto, nunca ao aparelho que já começou a fechar.
    const fechando = estado.indice === CENAS.length - 2 && estado.mistura > 0;
    return fechando || estado.aberto < .5 ? [] : etiquetas(estado.id, celular);
  }
  function reservarEtiquetas(area, largura, celular, ativa) {
    if (celular || !ativa) return { ...area };
    return { ...area, right: Math.max(area.left + 1, area.right - (largura < 1000 ? 180 : 230)) };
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
  function areaLivre(largura, altura, textos, celular, margem = 24) {
    const visiveis = textos.filter((r) => r.bottom > 0 && r.top < altura);
    if (!visiveis.length) return { left: 0, top: 0, right: largura, bottom: altura };
    if (!celular) return { left: Math.min(largura, Math.ceil(Math.max(...visiveis.map((r) => r.right)) + margem)), top: 0, right: largura, bottom: altura };
    // No celular, escolhe o maior intervalo vertical sem título nem parágrafo.
    const intervalos = visiveis.map((r) => [Math.max(0, r.top - margem), Math.min(altura, r.bottom + margem)]).sort((a, b) => a[0] - b[0]);
    let fim = 0, melhor = [0, 0];
    for (const [inicio, ultimo] of [...intervalos, [altura, altura]]) {
      if (inicio - fim > melhor[1] - melhor[0]) melhor = [fim, inicio];
      fim = Math.max(fim, ultimo);
    }
    return { left: 0, top: Math.ceil(melhor[0]), right: largura, bottom: Math.floor(melhor[1]) };
  }
  // A fronteira entre capítulos atravessa o centro da janela. Os patamares
  // mantêm a câmera parada enquanto se leem as anotações de cada peça.
  const unidade = v => Math.max(0, Math.min(1, v));
  function posicaoRolagem(secoes, altura, reduzir = false) {
    for (let i = 1; i < secoes.length; i++) {
      const t = secoes[i].top / altura;
      if (t > .2) return i - 1 + (reduzir ? Number(t <= .5) : unidade((.8 - t) / .6));
    }
    return secoes.length - 1;
  }

  // Nos últimos 80% de uma janela antes de cada fronteira a câmera depende
  // da distância até ela. No restante, preserva a fração já lida do capítulo.
  function remapearRolagem(y, antes, hAntes, totalAntes, depois, h, total) {
    let i = 0;
    while (i + 1 < antes.length && y >= antes[i + 1].absoluto) i++;
    const a = antes[i], b = depois[i], local = y - a.absoluto;
    const fim = i === antes.length - 1;
    const leitura = fim ? totalAntes - hAntes - a.absoluto : a.height - .8 * hAntes;
    const nova = fim ? total - h - b.absoluto : b.height - .8 * h;
    if (fim || local <= leitura) return b.absoluto + unidade(local / Math.max(1, leitura)) * nova;
    return b.absoluto + b.height - (a.height - local) * h / hAntes;
  }

  function comporRolagem(secoes, y, h, reduzir, estado) {
    const fim = secoes.length - 1;
    for (const s of secoes) {
      s.top = s.absoluto - y;
      s.alfa = 0;
      // Desloca apenas o excedente de capítulos altos e o final com rodapé.
      s.deslocamento = s === secoes[fim] ? Math.min(0, s.top)
        : Math.min(0, Math.max(s.top, h - s.height));
    }
    const p = posicaoRolagem(secoes, h, reduzir);
    interpolar(p, estado);
    estado.posicao = p;
    const i = Math.round(p), atual = secoes[i];
    // A câmera troca de coluna entre a saída do hero e a entrada de Inside.
    // No fechamento percorre o mesmo caminho de volta.
    estado.coluna = unidade(Math.min(p, fim - p) * 2);
    const topo = atual.top / h, fundo = (atual.top + atual.height) / h;
    if (reduzir) {
      atual.alfa = 1;
      estado.rotulos = Number(topo < .4 && (i === fim || fundo > .6));
    } else if (i === 0 || i === fim) {
      const distancia = i === 0 ? 1 - fundo : topo;
      atual.alfa = unidade(1 - distancia / .2);
      // As chamadas saem antes do texto e só voltam depois dele na volta.
      estado.rotulos = unidade(1 - distancia / .12);
    } else {
      atual.alfa = unidade(1 - 2 * Math.abs(p - i));
      // Sem trocar a ordem vertical dos fios enquanto ainda estão visíveis.
      estado.rotulos = unidade(Math.min(.2 - topo, fundo - .8) / .15);
    }
    return estado;
  }
  function enquadrarTransicao(pontos, tangente, aspecto, area, largura, altura, preferido = null) {
    // Resolve o quadro atual inteiro; interpolar distâncias prontas não garante os limites.
    const ajuste = enquadrar(pontos, tangente, aspecto,
      Math.max(1, area.right - area.left) / largura * .75,
      Math.max(1, area.bottom - area.top) / altura * .75);
    const distancia = Math.max(ajuste.distancia, preferido?.distancia ?? 0);
    const xs = pontos.map(([x, , z]) => x / ((distancia - z) * tangente * aspecto));
    const ys = pontos.map(([, y, z]) => y / ((distancia - z) * tangente));
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const margemX = (area.right - area.left) / largura * .25, margemY = (area.bottom - area.top) / altura * .25;
    const limitar = (v, min, max) => Math.max(min, Math.min(max, v));
    return { distancia,
      deslocamentoX: limitar((x0 + x1) / 2 - (preferido?.x ?? (area.left + area.right) / largura - 1),
        x1 - (2 * area.right / largura - 1) + margemX, x0 - (2 * area.left / largura - 1) - margemX),
      deslocamentoY: limitar((y0 + y1) / 2 - (preferido?.y ?? 1 - (area.top + area.bottom) / altura),
        y1 - (1 - 2 * area.top / altura) + margemY, y0 - (1 - 2 * area.bottom / altura) - margemY),
    };
  }

  function interpolar(posicao, saida = null) {
    const p = Math.max(0, Math.min(CENAS.length - 1, posicao));
    const i = Math.min(CENAS.length - 2, Math.floor(p)), a = CENAS[i], b = CENAS[i + 1];
    const t = p - i, u = t * t * (3 - 2 * t);
    const estado = saida ?? { foco: {} }; estado.id=u<.5?a.id:b.id;estado.indice=i;estado.mistura=u;
    for (const k of CAMPOS_CENA) estado[k] = a[k] + (b[k] - a[k]) * u;
    for (const nome of NOMES) {
      const pa=!a.pecas.length||a.pecas.includes(nome)?1:.3,pb=!b.pecas.length||b.pecas.includes(nome)?1:.3;
      estado.foco[nome]=pa+(pb-pa)*u;
    }
    return estado;
  }
  const CAMPOS_CENA=['aberto','casco','azimute','elevacao'];
  const NOMES=PASSOS.flatMap(p=>p.pecas);
  function separacaoPeca(p,i,n){
    const atraso=n>1?.28*i/(n-1):0,t=Math.max(0,Math.min(1,(p-atraso)/.72));
    return 1-(1-t)**3;
  }
  const TRAJETORIAS = Object.fromEntries(NOMES.map(nome=>[nome,{atraso:0,duracao:1,z:0}]));
  function posePeca(p,nome,voltando=false,saida={}) {
    // Um progresso reversível: as distâncias verticais crescem sem arco.
    const u=unidade(p), t=u*u*(3-2*u);
    saida.x=saida.y=saida.rx=saida.ry=saida.rz=0;
    saida.z=TRAJETORIAS[nome].z*t;
    return saida;
  }
  const explosao = (t, e) => Math.max(1 - t, e);
  function cruzaRetangulo(a,b,m=8){return a.left<b.right+m&&a.right>b.left-m&&a.top<b.bottom+m&&a.bottom>b.top-m;}
  function fioCruza(linha,trechos,b,m=8){
    for(let i=0;i<trechos*4;i+=4){
      if(Math.min(linha[i],linha[i+2])<b.right+m&&Math.max(linha[i],linha[i+2])>b.left-m&&Math.min(linha[i+1],linha[i+3])<b.bottom+m&&Math.max(linha[i+1],linha[i+3])>b.top-m)return true;
    }return false;
  }
  return { poseCena, DESLIZAMENTOS, configurarExplosao, remapearRolagem, comporRolagem, cruzaRetangulo, fioCruza, PASSOS, explodir, linhaDoTempo, controle, explosao, CENAS, ETIQUETAS, interpolar, etiquetas, enquadrar, traduzir, areaLivre, posicaoRolagem, enquadrarTransicao, etiquetasDoEstado, reservarEtiquetas, separacaoPeca, TRAJETORIAS, posePeca };
})();
if (typeof module === 'object' && module.exports) module.exports = OpenChordMontagem;
