const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const { conferir } = require("./criterios");

const caminhoCasos = path.resolve(
  __dirname,
  "../../../construtor/tests/casos_criterios.json"
);

const { casos } = JSON.parse(fs.readFileSync(caminhoCasos, "utf8"));

let aprovados = 0;

for (const caso of casos) {
  const resultado = conferir(caso.criterios, caso.tela);

  try {
    assert.deepEqual(resultado, caso.esperado);
    console.log(`✓ ${caso.nome}`);
    aprovados++;
  } catch (erro) {
    console.error(`✗ ${caso.nome}`);
    console.error(erro.message);
    process.exitCode = 1;
  }
}

console.log(`\n${aprovados}/${casos.length} casos aprovados.`);
