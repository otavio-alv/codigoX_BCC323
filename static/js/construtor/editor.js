// editor de telas parecido com o app inventor.
// paleta a esquerda, celular no meio e propriedades a direita (embaixo no celular).
// arrastar e soltar com a api nativa do html5, e tudo tambem funciona pelo teclado.
(function () {
  "use strict";

  var dadosNo = document.getElementById("dados-editor");
  if (!dadosNo || !window.Criterios || !window.Propriedades) return;

  var DADOS = JSON.parse(dadosNo.textContent);
  var ARRANJOS = ["arranjo_horizontal", "arranjo_vertical"];
  var PALETA = ["rotulo", "botao", "caixa_texto", "imagem", "arranjo_vertical", "arranjo_horizontal"];
  var NOMES = window.Propriedades.NOMES;
  var MAX_COMPONENTES = 40;

  var tela = DADOS.tela && Array.isArray(DADOS.tela.componentes) ? DADOS.tela : { componentes: [] };
  var selecionado = null;
  var arrastando = null; // {novo: tipo} ou {id: id}
  var temporizadorSalvar = null;

  var noTela = document.getElementById("tela");
  var noPaleta = document.getElementById("paleta");
  var noPropriedades = document.getElementById("propriedades");
  var noAcoes = document.getElementById("acoes-componente");
  var noCriterios = document.getElementById("lista-criterios");
  var noSalvo = document.getElementById("estado-salvo");
  var noAnuncio = document.getElementById("anuncio");
  var noResultado = document.getElementById("resultado-tela");
  var botaoConcluir = document.getElementById("botao-concluir-tela");

  // ---------------------------------------------------------------- utilidades

  function el(tag, classe, texto) {
    var no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined) no.textContent = texto;
    return no;
  }

  function anunciar(texto) {
    noAnuncio.textContent = "";
    window.setTimeout(function () {
      noAnuncio.textContent = texto;
    }, 50);
  }

  function ehArranjo(tipo) {
    return ARRANJOS.indexOf(tipo) !== -1;
  }

  function todos() {
    var saida = [];
    tela.componentes.forEach(function (c) {
      saida.push(c);
      (c.filhos || []).forEach(function (f) {
        saida.push(f);
      });
    });
    return saida;
  }

  function novoId() {
    var maior = 0;
    todos().forEach(function (c) {
      var n = parseInt(String(c.id).replace(/\D/g, ""), 10);
      if (!isNaN(n) && n > maior) maior = n;
    });
    return "c" + (maior + 1);
  }

  function novoComponente(tipo) {
    var props = JSON.parse(JSON.stringify(DADOS.padroes[tipo] || {}));
    var comp = { id: novoId(), tipo: tipo, props: props };
    if (ehArranjo(tipo)) comp.filhos = [];
    return comp;
  }

  // devolve {lista, indice, comp, pai} do componente com esse id
  function localizar(id) {
    for (var i = 0; i < tela.componentes.length; i++) {
      var c = tela.componentes[i];
      if (c.id === id) return { lista: tela.componentes, indice: i, comp: c, pai: null };
      var filhos = c.filhos || [];
      for (var j = 0; j < filhos.length; j++) {
        if (filhos[j].id === id) return { lista: filhos, indice: j, comp: filhos[j], pai: c };
      }
    }
    return null;
  }

  function descrever(comp) {
    var p = comp.props || {};
    var nome = NOMES[comp.tipo] || comp.tipo;
    if (p.texto) return nome + ": " + p.texto;
    if (p.dica) return nome + ": " + p.dica;
    if (p.imagem) return nome + ": " + p.imagem.replace(".svg", "");
    return nome;
  }

  // ---------------------------------------------------------------- mudancas

  function mudou() {
    renderizarTela();
    renderizarAcoes();
    atualizarCriterios();
    agendarSalvar();
  }

  function adicionar(tipo, destino) {
    if (todos().length >= MAX_COMPONENTES) {
      anunciar("A tela já tem o máximo de " + MAX_COMPONENTES + " componentes.");
      return;
    }
    var comp = novoComponente(tipo);
    // destino: {pai: arranjo ou null, indice}
    if (!destino) {
      var sel = selecionado ? localizar(selecionado) : null;
      if (sel && ehArranjo(sel.comp.tipo) && !ehArranjo(tipo)) {
        destino = { pai: sel.comp, indice: sel.comp.filhos.length };
      } else {
        destino = { pai: null, indice: tela.componentes.length };
      }
    }
    if (destino.pai && ehArranjo(tipo)) destino = { pai: null, indice: tela.componentes.length };
    var lista = destino.pai ? destino.pai.filhos : tela.componentes;
    lista.splice(destino.indice, 0, comp);
    selecionado = comp.id;
    anunciar(NOMES[tipo] + " adicionado" + (destino.pai ? " dentro do " + NOMES[destino.pai.tipo] : "") + ".");
    mudou();
    renderizarPropriedades();
    focarComponente(comp.id);
  }

  function remover(id) {
    var achado = localizar(id);
    if (!achado) return;
    achado.lista.splice(achado.indice, 1);
    if (selecionado === id) selecionado = null;
    anunciar(NOMES[achado.comp.tipo] + " removido.");
    mudou();
    renderizarPropriedades();
  }

  function mover(id, delta) {
    var achado = localizar(id);
    if (!achado) return;
    var novo = achado.indice + delta;
    if (novo < 0 || novo >= achado.lista.length) return;
    achado.lista.splice(achado.indice, 1);
    achado.lista.splice(novo, 0, achado.comp);
    anunciar(NOMES[achado.comp.tipo] + (delta < 0 ? " subiu." : " desceu."));
    mudou();
    focarComponente(id);
  }

  // tira o componente de dentro do arranjo, ou coloca no arranjo logo acima dele
  function trocarDeArranjo(id) {
    var achado = localizar(id);
    if (!achado || ehArranjo(achado.comp.tipo)) return;
    if (achado.pai) {
      achado.lista.splice(achado.indice, 1);
      var posPai = tela.componentes.indexOf(achado.pai);
      tela.componentes.splice(posPai + 1, 0, achado.comp);
      anunciar(NOMES[achado.comp.tipo] + " saiu do arranjo.");
    } else {
      var anterior = null;
      for (var i = achado.indice - 1; i >= 0; i--) {
        if (ehArranjo(tela.componentes[i].tipo)) {
          anterior = tela.componentes[i];
          break;
        }
      }
      if (!anterior) {
        anunciar("Não há arranjo acima deste componente.");
        return;
      }
      achado.lista.splice(achado.indice, 1);
      anterior.filhos.push(achado.comp);
      anunciar(NOMES[achado.comp.tipo] + " entrou no " + NOMES[anterior.tipo] + ".");
    }
    mudou();
    focarComponente(id);
  }

  function selecionar(id) {
    selecionado = id;
    renderizarTela();
    renderizarAcoes();
    renderizarPropriedades();
  }

  function mudarPropriedade(chave, valor) {
    var achado = selecionado ? localizar(selecionado) : null;
    if (!achado) return;
    achado.comp.props[chave] = valor;
    renderizarTela();
    atualizarCriterios();
    agendarSalvar();
  }

  // ---------------------------------------------------------------- arrastar e soltar

  function soltarEm(destino) {
    if (!arrastando) return;
    if (arrastando.novo) {
      adicionar(arrastando.novo, destino);
    } else {
      var achado = localizar(arrastando.id);
      if (!achado) return;
      if (destino.pai && (ehArranjo(achado.comp.tipo) || destino.pai.id === achado.comp.id)) return;
      var mesmaLista = (destino.pai ? destino.pai.filhos : tela.componentes) === achado.lista;
      achado.lista.splice(achado.indice, 1);
      var indice = destino.indice;
      if (mesmaLista && achado.indice < indice) indice -= 1;
      var lista = destino.pai ? destino.pai.filhos : tela.componentes;
      lista.splice(indice, 0, achado.comp);
      selecionado = achado.comp.id;
      anunciar(NOMES[achado.comp.tipo] + " mudou de lugar.");
      mudou();
      renderizarPropriedades();
    }
    arrastando = null;
  }

  function prepararAlvo(no, calcularDestino) {
    no.addEventListener("dragover", function (evento) {
      if (!arrastando) return;
      evento.preventDefault();
      evento.stopPropagation();
      no.classList.add(no.classList.contains("comp") ? "alvo-soltar" : "arranjo-alvo");
    });
    no.addEventListener("dragleave", function () {
      no.classList.remove("alvo-soltar", "arranjo-alvo");
    });
    no.addEventListener("drop", function (evento) {
      evento.preventDefault();
      evento.stopPropagation();
      no.classList.remove("alvo-soltar", "arranjo-alvo");
      soltarEm(calcularDestino());
    });
  }

  // ---------------------------------------------------------------- desenho

  function visualDe(comp) {
    var p = comp.props || {};
    var tamanho = "tam-" + (p.tamanho || "medio");
    if (comp.tipo === "rotulo") {
      var texto = el("p", tamanho, p.texto || "Rótulo vazio");
      texto.style.color = p.cor_texto || "#1E1E24";
      if (!p.texto) texto.classList.add("italic", "text-gray-600");
      return texto;
    }
    if (comp.tipo === "botao") {
      var botao = el("span", "fake-botao " + tamanho, p.texto || "Botão");
      botao.style.backgroundColor = p.cor_fundo;
      botao.style.color = p.cor_texto;
      return botao;
    }
    if (comp.tipo === "caixa_texto") {
      var caixa = el("span", "fake-caixa", p.dica || "Caixa de texto");
      if (p.senha) caixa.textContent = (p.dica ? p.dica + " " : "") + "(senha: ••••••)";
      return caixa;
    }
    if (comp.tipo === "imagem") {
      var img = DADOS.galeria.filter(function (g) {
        return g.nome === p.imagem;
      })[0];
      if (!img) return el("span", "fake-caixa text-center", "Escolha uma imagem");
      var figura = el("img", "mx-auto h-28 w-28");
      figura.src = img.url;
      figura.alt = "";
      return figura;
    }
    return el("span", "", NOMES[comp.tipo] || comp.tipo);
  }

  function noComponente(comp, pai) {
    var no = el("div", "comp" + (comp.id === selecionado ? " comp-selecionado" : ""));
    no.setAttribute("role", "listitem");
    no.tabIndex = 0;
    no.draggable = true;
    no.dataset.id = comp.id;
    no.setAttribute("aria-label", descrever(comp) + (comp.id === selecionado ? " (selecionado)" : ""));

    if (ehArranjo(comp.tipo)) {
      no.appendChild(el("span", "mb-1 block text-xs font-semibold text-codigo-agua-escuro", NOMES[comp.tipo]));
      var area = el("div", "arranjo " + (comp.tipo === "arranjo_vertical" ? "arranjo-vertical" : "arranjo-horizontal"));
      area.setAttribute("role", "list");
      area.setAttribute("aria-label", "Dentro do " + NOMES[comp.tipo]);
      if (comp.filhos.length === 0) {
        area.appendChild(el("span", "text-sm text-gray-600", "Solte componentes aqui"));
      }
      comp.filhos.forEach(function (filho) {
        area.appendChild(noComponente(filho, comp));
      });
      prepararAlvo(area, function () {
        return { pai: comp, indice: comp.filhos.length };
      });
      no.appendChild(area);
    } else {
      no.appendChild(visualDe(comp));
    }

    no.addEventListener("click", function (evento) {
      evento.stopPropagation();
      selecionar(comp.id);
      focarComponente(comp.id);
    });
    no.addEventListener("keydown", function (evento) {
      if (evento.target !== no) return;
      if (evento.key === "Enter" || evento.key === " ") {
        evento.preventDefault();
        selecionar(comp.id);
        focarComponente(comp.id);
      } else if (evento.key === "Delete" || evento.key === "Backspace") {
        evento.preventDefault();
        remover(comp.id);
      } else if (evento.altKey && evento.key === "ArrowUp") {
        evento.preventDefault();
        mover(comp.id, -1);
      } else if (evento.altKey && evento.key === "ArrowDown") {
        evento.preventDefault();
        mover(comp.id, 1);
      }
    });
    no.addEventListener("dragstart", function (evento) {
      evento.stopPropagation();
      arrastando = { id: comp.id };
      evento.dataTransfer.effectAllowed = "move";
      evento.dataTransfer.setData("text/plain", comp.id);
      no.classList.add("comp-arrastando");
    });
    no.addEventListener("dragend", function () {
      arrastando = null;
      no.classList.remove("comp-arrastando");
    });
    // soltar em cima de um componente coloca antes dele
    prepararAlvo(no, function () {
      var achado = localizar(comp.id);
      return { pai: pai, indice: achado ? achado.indice : 0 };
    });
    return no;
  }

  function renderizarTela() {
    noTela.innerHTML = "";
    if (tela.componentes.length === 0) {
      noTela.appendChild(
        el("p", "m-auto text-center text-gray-700", "Arraste componentes para cá ou use o botão Adicionar.")
      );
    }
    tela.componentes.forEach(function (comp) {
      noTela.appendChild(noComponente(comp, null));
    });
  }

  function focarComponente(id) {
    var no = noTela.querySelector('[data-id="' + id + '"]');
    if (no) no.focus();
  }

  function botaoAcao(texto, acao, desabilitado) {
    var b = el("button", "btn btn-secundario px-3 py-1.5 text-sm");
    b.type = "button";
    b.disabled = !!desabilitado;
    b.textContent = texto;
    b.addEventListener("click", acao);
    return b;
  }

  function renderizarAcoes() {
    noAcoes.innerHTML = "";
    var achado = selecionado ? localizar(selecionado) : null;
    if (!achado) return;
    var id = achado.comp.id;
    noAcoes.appendChild(botaoAcao("Subir", function () { mover(id, -1); }, achado.indice === 0));
    noAcoes.appendChild(
      botaoAcao("Descer", function () { mover(id, 1); }, achado.indice === achado.lista.length - 1)
    );
    if (!ehArranjo(achado.comp.tipo)) {
      noAcoes.appendChild(
        botaoAcao(achado.pai ? "Tirar do arranjo" : "Pôr no arranjo de cima", function () {
          trocarDeArranjo(id);
        })
      );
    }
    var lixeira = botaoAcao("Remover", function () { remover(id); });
    lixeira.className = "btn btn-destaque px-3 py-1.5 text-sm";
    lixeira.setAttribute("aria-label", "Remover " + descrever(achado.comp));
    noAcoes.appendChild(lixeira);
  }

  function renderizarPropriedades() {
    var achado = selecionado ? localizar(selecionado) : null;
    window.Propriedades.renderizar(
      noPropriedades,
      achado ? achado.comp : null,
      { cores: DADOS.cores, tamanhos: DADOS.tamanhos, galeria: DADOS.galeria },
      mudarPropriedade
    );
  }

  function renderizarPaleta() {
    PALETA.forEach(function (tipo) {
      var item = el(
        "li",
        "paleta-item flex items-center justify-between gap-2 rounded-cartilha border-2 border-codigo-texto bg-white px-3 py-2"
      );
      item.draggable = true;
      item.appendChild(el("span", "font-semibold", NOMES[tipo]));
      var botao = el("button", "btn btn-primario px-3 py-1 text-sm");
      botao.type = "button";
      botao.textContent = "Adicionar";
      botao.setAttribute("aria-label", "Adicionar " + NOMES[tipo]);
      botao.addEventListener("click", function () {
        adicionar(tipo);
      });
      item.appendChild(botao);
      item.addEventListener("dragstart", function (evento) {
        arrastando = { novo: tipo };
        evento.dataTransfer.effectAllowed = "copy";
        evento.dataTransfer.setData("text/plain", tipo);
      });
      item.addEventListener("dragend", function () {
        arrastando = null;
      });
      noPaleta.appendChild(item);
    });
  }

  // ---------------------------------------------------------------- criterios e salvar

  function atualizarCriterios() {
    var criterios = DADOS.criterios || [];
    noCriterios.innerHTML = "";
    var faltam = 0;
    criterios.forEach(function (criterio) {
      var ok = window.Criterios.criterioAtendido(criterio, tela.componentes);
      if (!ok) faltam += 1;
      var item = el(
        "li",
        "flex items-start gap-2 rounded-cartilha border-2 border-codigo-texto px-3 py-2 " +
          (ok ? "bg-emerald-50" : "bg-codigo-amarelo-claro")
      );
      item.appendChild(el("span", "font-bold", ok ? "✓" : "•"));
      item.appendChild(el("span", "", (ok ? "Feito: " : "Falta: ") + criterio.dica));
      noCriterios.appendChild(item);
    });
    botaoConcluir.disabled = faltam > 0;
  }

  function agendarSalvar() {
    noSalvo.textContent = "Salvando...";
    window.clearTimeout(temporizadorSalvar);
    temporizadorSalvar = window.setTimeout(salvar, 800);
  }

  async function salvar() {
    var resposta = await window.CodigoX.enviarJSON(DADOS.urls.salvar, tela);
    if (resposta.ok) {
      noSalvo.textContent = "Tudo salvo.";
    } else {
      noSalvo.textContent = (resposta.dados && resposta.dados.erro) || "Não consegui salvar agora.";
    }
  }

  botaoConcluir.addEventListener("click", async function () {
    window.clearTimeout(temporizadorSalvar);
    botaoConcluir.disabled = true;
    noResultado.innerHTML = "";
    var resposta = await window.CodigoX.enviarJSON(DADOS.urls.concluir, tela);
    var dados = resposta.dados || {};
    var caixa = el("div", "rounded-cartilha border-3 border-codigo-texto px-4 py-3 font-medium");
    if (resposta.ok && dados.ok) {
      noSalvo.textContent = "Tudo salvo.";
      caixa.classList.add("bg-emerald-50");
      caixa.appendChild(el("p", "", dados.mensagem + " Agora você tem " + dados.total + " pontos."));
      var link = el("a", "btn btn-primario btn-grande mt-3", dados.proximo ? "Ir para o próximo desafio" : "Voltar para a minha trilha");
      link.href = dados.proximo || DADOS.urls.painel;
      caixa.appendChild(link);
    } else {
      botaoConcluir.disabled = false;
      caixa.classList.add("bg-red-50");
      caixa.appendChild(el("p", "", dados.erro || "Quase lá! Confira o que falta:"));
      var lista = el("ul", "mt-2 list-disc pl-6");
      (dados.dicas || []).forEach(function (dica) {
        lista.appendChild(el("li", "", dica));
      });
      caixa.appendChild(lista);
    }
    caixa.tabIndex = -1;
    noResultado.appendChild(caixa);
    caixa.focus();
  });

  // soltar no fundo da tela coloca no fim
  prepararAlvo(noTela, function () {
    return { pai: null, indice: tela.componentes.length };
  });
  noTela.classList.add("celular-tela");

  renderizarPaleta();
  renderizarTela();
  renderizarAcoes();
  renderizarPropriedades();
  atualizarCriterios();
})();
