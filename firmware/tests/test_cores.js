// Cores do simulador (firmware/web/cores.js): a mensagem do visualizador 3D e a tinta legível.
// Roda no make test: node firmware/tests/test_cores.js
const { validar, tinta } = require('../web/cores.js');

let n = 0, falhas = 0;
const check = (ok, msg) => { n++; if (!ok) { falhas++; console.log('  FALHOU ' + msg); } };
const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const T = 'openchord.cores';

// Mensagem completa e parciais.
const tudo = { tipo: T, tampa: '#112233', laterais: '#AABBCC', botoes: ['#000000', '#ffffff', '#e23d31'] };
check(igual(validar(tudo), { tampa: '#112233', laterais: '#AABBCC', botoes: ['#000000', '#ffffff', '#e23d31'] }), 'mensagem completa');
check(igual(validar({ tipo: T, tampa: '#112233' }), { tampa: '#112233' }), 'só a tampa');
check(igual(validar({ tipo: T, laterais: '#010203' }), { laterais: '#010203' }), 'só as laterais');
check(igual(validar({ tipo: T, botoes: ['#111111', '#222222', '#333333'] }), { botoes: ['#111111', '#222222', '#333333'] }), 'só os botões');
check(igual(validar({ tipo: T, tampa: 'azul', laterais: '#010203' }), { laterais: '#010203' }), 'campo inválido fica de fora, o válido vale');
check(igual(validar({ tipo: T, tampa: '#010203', extra: '#ffffff' }), { tampa: '#010203' }), 'campo desconhecido é ignorado');
const b = ['#111111', '#222222', '#333333'];
check(validar({ tipo: T, botoes: b }).botoes !== b, 'botoes é uma cópia');

// Voltar ao padrão ("Cores do modelo" no visualizador).
check(igual(validar({ tipo: T, padrao: true }), { padrao: true }), 'padrao: true');
check(igual(validar({ tipo: T, padrao: true, tampa: '#112233' }), { padrao: true }), 'padrao vale sozinho, cores ignoradas');
check(igual(validar({ tipo: T, padrao: false, tampa: '#112233' }), { tampa: '#112233' }), 'padrao: false não volta ao padrão');
for (const v of ['true', 1, {}, null]) check(validar({ tipo: T, padrao: v }) === null, `padrao ${JSON.stringify(v)} recusado`);
check(validar({ tipo: 'outra', padrao: true }) === null, 'padrao de outro tipo é ignorado');

// Mensagens ignoradas.
check(validar({ tipo: 'outra', tampa: '#112233' }) === null, 'outro tipo');
check(validar({ tampa: '#112233' }) === null, 'sem tipo');
check(validar({ tipo: T }) === null, 'sem campo nenhum');
for (const m of [null, undefined, 'openchord.cores', 42, ['#112233']]) check(validar(m) === null, `não é objeto: ${JSON.stringify(m)}`);
for (const v of ['#12345', '#1234567', '112233', '#gg0000', ' #112233', '#112233 ', '#112233\n', '#fff', 'red',
  'rgb(1, 2, 3)', '', 0x112233, null, ['#112233'], { toString: () => '#112233' }])
  check(validar({ tipo: T, tampa: v }) === null, `tampa ${JSON.stringify(v)} recusada`);
for (const v of [['#111111', '#222222'], ['#111111', '#222222', '#333333', '#444444'], ['#111111', '#222222', 'red'],
  ['#111111', '#222222', null], '#111111,#222222,#333333', { 0: '#111111', 1: '#222222', 2: '#333333', length: 3 }])
  check(validar({ tipo: T, botoes: v }) === null, `botoes ${JSON.stringify(v)} recusado`);

// Tinta: preto ou branco pelo contraste.
check(tinta('#000000') === '#ffffff', 'preto: tinta branca');
check(tinta('#ffffff') === '#000000', 'branco: tinta preta');
check(tinta('#83443b') === '#ffffff', 'tampa padrão (terracota): branca');
check(tinta('#7a7a7a') === '#000000', 'HOLD padrão (cinza): preta');
check(tinta('#a97945') === '#000000', 'SOM padrão (caramelo): preta');
check(tinta('#9c5324') === '#ffffff', 'MODO padrão (laranja queimado): branca');
check(tinta('#1E3A8A') === '#ffffff', 'azul escuro, maiúsculas: branca');
check(tinta('#777777') === '#000000' && tinta('#757575') === '#ffffff', 'a virada fica no cinza do meio (L ≈ 0,18)');

console.log(`cores: ${n} verificações, ${falhas} falhas`);
process.exit(falhas ? 1 : 0);
