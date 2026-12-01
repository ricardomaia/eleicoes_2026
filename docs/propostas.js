/* Aba Propostas de melhoria: fragilidades do processo eleitoral e o que mudar.
   Carregado antes de app.js. propMontar() é chamada por renderizar.propostas (app.js) e usa o que
   app.js define ($, esc, abrir) e o que investigando.js define (INV_CASOS, para os títulos dos casos).
   Duas origens: "medido", quando a fragilidade foi observada nos arquivos do TSE ao analisar um caso da
   aba Investigando; "agenda", quando vem do dossiê de segurança da urna e do roteiro de testes do autor,
   escritos a partir dos relatórios públicos dos Testes Públicos de Segurança (TPS), das auditorias de
   código de 2022 e da literatura, e não foi medida aqui. */
"use strict";

const PROP_RES = "https://www.tse.jus.br/legislacao/compilada/res/2026/resolucao-no-23-751-de-26-de-fevereiro-de-2026";
const PROP_EDITAL = "https://www.tse.jus.br/eleicoes/arquivos/edital-2025/%40%40display-file/file/Edital-2025.pdf";
const PROP_ORIGEM = {
  medido: ["medido", "Medido neste painel"],
  agenda: ["agenda", "Agenda de testes"],
  ambos: ["medido", "Medido e agenda de testes"],
};

const PROP_AREAS = [
  { id: "A", titulo: "Quem opera a urna: o registro dos mesários",
    intro: "Antes de abrir a votação, cada mesário registra presença no Terminal do Mesário: digita o número do título e a urna lê a digital (Resolução TSE 23.751/2026, arts. 123 e 127, II). O registro se repete no encerramento. Os logs de 600 seções sorteadas mostram o que a urna confere nesse momento." },
  { id: "B", titulo: "Habilitação do eleitor sem a digital dele",
    intro: "Quando a digital do eleitor não é reconhecida em quatro tentativas, o presidente da mesa pergunta o ano de nascimento e o digita; a urna confere com o cadastro e pede a digital do mesário para registrar quem autorizou, e o eleitor assina o Caderno de Votação (art. 135). O eleitor sem biometria no cadastro é habilitado pelo ano de nascimento (art. 134). No 2º turno, as mesas habilitaram sem a digital 8.632.488 eleitores que têm biometria cadastrada, 6,73% do comparecimento." },
  { id: "C", titulo: "Troca de urnas e recuperação de dados",
    intro: "Quando uma urna falha no dia da eleição, outra assume a seção, e quando a mídia de resultado não pode ser lida, há procedimentos para recuperá-la (arts. 231 a 240). O pacote de arquivos publicado de cada seção reúne o boletim, o Registro Digital do Voto (RDV) e o log das urnas que operaram." },
  { id: "D", titulo: "Publicação dos dados",
    intro: "Duas publicações analisadas na aba Investigando partiram de leituras erradas dos arquivos do TSE que um formato mais claro, ou uma publicação no prazo, teria evitado." },
  { id: "E", titulo: "Auditoria do resultado",
    intro: "Os arquivos de cada seção são públicos: o boletim, o RDV, com cada voto em ordem embaralhada, e o log da urna. Qualquer pessoa pode refazer as contas. A pergunta é se essa conferência é feita de forma completa e rotineira." },
  { id: "F", titulo: "Segurança do software e do equipamento",
    intro: "O Teste Público de Segurança (TPS) é o programa em que o TSE convida pesquisadores a atacar a urna, em ambiente controlado e com equipamento do Tribunal. As propostas desta área vêm do roteiro de testes do autor e dependem do edital de cada edição ou de um programa complementar autorizado; nenhuma foi medida aqui, e nenhuma trata de urna em uso numa eleição. Nenhuma edição do TPS demonstrou alteração de resultado que escapasse às conferências existentes (boletim somável por seção, teste de integridade no dia da eleição, RDV)." },
];

const PROP_ITENS = [
  // ---------------- A. mesários
  { id: "A1", area: "A", origem: "medido", decide: "TSE: software da urna e preparação da mídia de carga",
    titulo: "Conferir o número digitado com a lista de mesários nomeados para a seção",
    observado: [
      "A urna aceita qualquer número de 12 dígitos cujos dígitos verificadores batam, sem consultar a lista de nomeados. Em Petrópolis (RJ) e em Mogi Mirim (SP), mesários digitaram o número 000000000400 nos dois turnos, e as duas urnas o aceitaram. Um título digitado errado que coincide com o de outra pessoa explica a maior parte dos 11.585 números registrados em mais de uma seção: em 24 dos 43 pares de municípios diferentes, o número certo da mesma pessoa aparece no mesmo log. Saber quem trabalhou em cada seção exige a ata, o Boletim de Identificação do Mesário e a digital gravada na urna.",
    ],
    proposta: "Gravar na mídia de carga a lista dos mesários nomeados para a seção e fazer a urna registrar, a cada registro, se o número consta da lista. Sem bloquear: a resolução permite remanejar mesários e nomear na hora um eleitor presente (art. 125), e esses casos ficariam marcados para conferência com a ata. O boletim de urna poderia trazer o total de registros fora da lista.",
    custo: "A nomeação teria de estar fechada antes da preparação das urnas. Remanejamentos feitos depois apareceriam como fora da lista, e a mesa teria de explicá-los na ata.",
    fontes: [{ caso: "mesarios-titulos-repetidos" }, { texto: "Resolução TSE nº 23.751/2026, arts. 123, 125 e 127", url: PROP_RES }] },
  { id: "A2", area: "A", origem: "medido", decide: "TSE: software da urna e preparação da mídia de carga",
    titulo: "Conferir a digital de todos os mesários, não só dos que votam na seção",
    observado: [
      "A urna só compara a digital do mesário com o cadastro quando ele é eleitor daquela seção. Nos 300 logs sorteados do 2º turno, 70% dos mesários registrados não eram eleitores da seção (827 contra 354), e em 37% das seções nenhum mesário teve a digital comparada com o cadastro. Para os demais, a urna grava a digital e a usa, ao longo do dia, para registrar quem autorizou cada habilitação manual de eleitor.",
    ],
    proposta: "Incluir na mídia de carga os modelos de digital dos mesários nomeados para a seção, para que a urna confira a identidade de todos no registro de presença.",
    custo: "Dado biométrico de mais pessoas em mais mídias. A proteção das digitais gravadas na mídia de carga é um dos pontos sem teste público (proposta B4); ampliar a base antes desse teste aumenta o dano de um eventual vazamento.",
    fontes: [{ caso: "reel-quem-opera-a-urna" }] },
  { id: "A3", area: "A", origem: "medido", decide: "TSE: software da urna",
    titulo: "Exigir o registro de pelo menos um mesário antes do primeiro eleitor",
    observado: [
      "Antes de abrir, a urna pergunta se haverá registro de mesários, o operador pode cancelar, e a votação abre do mesmo jeito. Nos 600 logs, 18 seções cancelaram o registro antes da primeira habilitação, e em 7 delas houve voto antes do primeiro registro, com os mesários registrados só no encerramento. A publicação analisada no caso contou 4.183 seções assim no 2º turno (0,84% do total), número compatível com a amostra (3 de 300). A resolução manda registrar a presença antes da votação (art. 123), mas a urna não impõe a regra.",
    ],
    proposta: "Não habilitar o primeiro eleitor sem pelo menos um mesário registrado. Se a decisão for não bloquear, exibir um aviso no Terminal do Mesário, registrar no log que o operador seguiu sem registro e contar no boletim as habilitações feitas antes do primeiro registro.",
    custo: "O bloqueio atrasa a abertura da seção quando o registro falha (leitor que não lê o dedo do mesário, número digitado errado). A versão com aviso e contagem não tem esse custo.",
    fontes: [{ caso: "reel-quem-opera-a-urna" }, { texto: "Resolução TSE nº 23.751/2026, art. 123", url: PROP_RES }] },
  // ---------------- B. habilitação
  { id: "B1", area: "B", origem: "medido", decide: "TSE: software da urna e formato do boletim",
    titulo: "Avisar e contar as liberações autorizadas por uma digital que não é de mesário registrado",
    observado: [
      "Se a digital de quem autoriza a habilitação manual não bate com nenhum mesário registrado, a urna grava a digital nova e habilita o eleitor. Nas 300 seções sorteadas do 2º turno, isso aconteceu em 2,5% das habilitações, o que dá cerca de 3,0 milhões no país. Em parte dos casos o leitor não reconhece o próprio mesário: numa seção do Ceará, cada uma das 45 liberações criou um arquivo de digital novo. As seções com mais habilitações manuais tiveram comparecimento menor que as outras seções da mesma zona, e não maior, que seria o padrão de votos dados no lugar de eleitores ausentes.",
    ],
    proposta: "Exibir no Terminal do Mesário um aviso quando a digital não for de mesário registrado e publicar no boletim de urna quantas liberações foram autorizadas assim e por quantas digitais diferentes.",
    custo: "Bloquear a liberação nesse caso pararia a seção sempre que o leitor falhasse com o mesário. Por isso a proposta é aviso e contagem pública, não bloqueio.",
    fontes: [{ caso: "reel-quem-opera-a-urna" }, { texto: "Resolução TSE nº 23.751/2026, art. 135", url: PROP_RES }] },
  { id: "B2", area: "B", origem: "medido", decide: "TSE: formato do boletim e dos arquivos de divulgação",
    titulo: "Publicar, por seção, como a urna habilitou cada eleitor",
    observado: [
      "O arquivo do boletim de urna traz três contagens que somam o comparecimento (eleitor sem biometria no cadastro, digital reconhecida, liberação manual), mas o boletim publicado em formato de tabela (BWeb) traz só a terceira, no campo QT_ELEI_BIOM_SEM_HABILITACAO. Quem autorizou cada liberação manual (mesário registrado, mesário conferido com o cadastro ou digital desconhecida) e quantos mesários a urna registrou e conferiu só aparecem no log de cada urna; para contá-los, este painel leu 600 logs. Uma publicação recente juntou esses grupos num único número, “14 milhões de votos pela palavra da mesa”.",
    ],
    proposta: "Acrescentar ao BWeb, por seção, a contagem de cada caminho de habilitação e o número de mesários registrados e de mesários com digital conferida. São totais da seção, que não identificam eleitor.",
    custo: "Mudança no formato dos arquivos de divulgação.",
    fontes: [{ caso: "reel-quem-opera-a-urna" }, { texto: "TSE, boletim de urna na web (BWeb) do 2º turno", url: "https://dadosabertos.tse.jus.br/dataset/resultados-2026-boletim-de-urna" }] },
  { id: "B3", area: "B", origem: "medido", decide: "TSE e TREs: procedimento de auditoria depois da eleição",
    titulo: "Conferir por amostragem as assinaturas do Caderno de Votação nas habilitações manuais",
    observado: [
      "O eleitor habilitado sem a digital assina o Caderno de Votação, e o reconhecido pela digital não assina (arts. 133, VII, e 135, § 1º, I). A urna não confere a assinatura: ela é prova em papel, e não há conferência sistemática dela. A medição feita neste painel enxerga efeitos em escala, comparando milhares de seções; uma mesa que habilitasse alguns eleitores ausentes numa única seção deixaria rastro só na digital gravada, no caderno e na ata.",
    ],
    proposta: "Depois de cada eleição, sortear seções, com peso maior para as que tiveram mais liberações por digital não registrada, e conferir, na presença de fiscais, as assinaturas das habilitações manuais com as do cadastro. Publicar o resultado agregado.",
    custo: "Trabalho dos cartórios e guarda dos cadernos até a conferência. As assinaturas são dado pessoal, e o relatório da conferência não as publicaria.",
    fontes: [{ caso: "reel-quem-opera-a-urna" }, { texto: "Resolução TSE nº 23.751/2026, arts. 133 e 135", url: PROP_RES }] },
  { id: "B4", area: "B", origem: "agenda", decide: "TSE: edital do TPS ou programa complementar",
    titulo: "Testar a biometria: o leitor, a ligação com a urna e as digitais gravadas na mídia",
    observado: [
      "O dossiê aponta quatro pontos sem teste público dedicado: se o leitor aceita uma réplica de digital e se detecta dedo vivo; se a ligação entre o leitor e a urna é autenticada, ou se uma leitura pode ser reapresentada ou inserida sem passar pelo sensor; como as digitais da seção são protegidas na mídia de carga, contra cópia e contra alteração; e se o momento da habilitação pode ser ligado à posição do voto no RDV. O edital do TPS de 2025 excluiu a identificação biométrica.",
      "Os logs medidos aqui dão o tamanho da dependência da conferência feita por pessoas: 7,1% das habilitações do 2º turno foram manuais, e 2,5% autorizadas por digital não registrada.",
    ],
    proposta: "Testes T-13 a T-16 do roteiro, num programa complementar com dados sintéticos ou de voluntários. O resultado diria quanto a identificação do eleitor depende do mesário e do fiscal.",
    custo: "Exige protocolo de proteção de dados. O dano de um ataque à biometria é local (um voto por vez, com a mesa presente), não nacional.",
    fontes: [{ texto: "Edital do TPS 2025 (itens excluídos do escopo)", url: PROP_EDITAL }, { texto: "Dossiê de segurança da urna, seção 7, e roteiro de testes, bloco F (autor, outubro de 2026)" }] },
  // ---------------- C. contingência
  { id: "C1", area: "C", origem: "medido", decide: "TSE: publicação de dados",
    titulo: "Publicar, por seção, quais urnas operaram e quantos votos cada uma recebeu",
    observado: [
      "Quando uma urna falha e é substituída, o pacote de arquivos da seção traz logs de mais de uma urna, às vezes repetidos. Em Teixeira de Freitas (BA), seção 175, os 136 votos da manhã não estão em nenhum log do pacote: estão na mídia de votação, de onde vêm o boletim e o RDV. Em Santa Maria de Jetibá (ES), a mesma urna de contingência rodou o Recuperador de Dados para duas seções, e o log dela entrou nos dois pacotes. Reconstruir o que aconteceu exigiu ler, linha por linha, as leituras de energia, os desligamentos e as trocas de urna de cada log.",
    ],
    proposta: "Publicar, para cada seção, uma tabela com cada urna que operou (número de série), o intervalo de horário, os votos computados por ela, o motivo da troca e o uso do Recuperador de Dados ou do Sistema de Apuração.",
    custo: "Baixo: as informações já estão nos logs e nas atas.",
    fontes: [{ caso: "mesarios-titulos-repetidos" }] },
  { id: "C2", area: "C", origem: "agenda", decide: "TSE: procedimento e publicação de dados",
    titulo: "Tornar rastreável a recuperação do boletim por digitação no Sistema de Apuração",
    observado: [
      "Quando a mídia de resultado não pode ser lida, a resolução permite gerar uma nova digitando os dados do boletim impresso no Sistema de Apuração (art. 235), e o relatório da Junta Eleitoral deve identificar as seções apuradas assim, com motivo e quantidade de votos (art. 240, § 2º). O dossiê registra o que a norma não esclarece: que identidade assina o arquivo gerado, que campos e logs distinguem a origem dele e o ligam ao boletim impresso e à decisão da Junta, quem autoriza a operação e como o sistema trata duplicidades e substituições. A assinatura do arquivo não prova que os números digitados são os do papel.",
    ],
    proposta: "Publicar em formato aberto a lista das seções apuradas pelo Sistema de Apuração, com motivo e votos, e documentar a identidade que assina o arquivo e o vínculo com o boletim impresso. Testar o fluxo em ambiente segregado, com seções sintéticas (teste T-09b do roteiro).",
    custo: "Documentação e, para o teste, um ambiente de homologação. Não exige chaves de produção.",
    fontes: [{ texto: "Resolução TSE nº 23.751/2026, arts. 231, 235, 237 e 240", url: PROP_RES }, { texto: "Dossiê de segurança da urna, seção 6.1 (autor, outubro de 2026)" }] },
  // ---------------- D. publicação
  { id: "D1", area: "D", origem: "medido", decide: "TSE: formato do boletim e dos arquivos de divulgação",
    titulo: "Publicar os horários com o fuso horário",
    observado: [
      "Os horários de abertura e encerramento no boletim são a hora local da seção, sem indicação de fuso. Um relatório que circulou dividiu as seções em “até 17h” e “depois das 17h” sem converter: o grupo “até 17h” reuniu as 32.026 seções do Acre, Amazonas, Mato Grosso do Sul, Mato Grosso, Rondônia e Roraima, que fecham às 15h ou 16h locais, e só elas deram 1,44 milhão da vantagem de Flávio naquele grupo. Em hora de Brasília, nenhuma seção fechou antes das 17h.",
    ],
    proposta: "Gravar os horários no padrão ISO 8601 com o deslocamento do fuso (por exemplo, 2026-10-25T16:00:48-04:00), ou acrescentar uma coluna com a hora de Brasília.",
    custo: "Baixo.",
    fontes: [{ caso: "dossie-pericial-independente" }] },
  { id: "D2", area: "D", origem: "medido", decide: "TSE: portal de dados abertos",
    titulo: "Manter o catálogo de dados abertos igual ao servidor de arquivos, com data e hash de cada versão",
    observado: [
      "O TSE gerou o BWeb do 2º turno em 26/10 às 7h42 e o colocou no servidor de arquivos naquele dia, mas a interface de consulta do portal de dados abertos ainda mostrava o conjunto como estava em 06/10, e a página do conjunto não tinha o link do arquivo de Roraima. A votação por candidato em cada seção do 2º turno só ficou disponível na madrugada de 27/10. Uma publicação afirmou que os dados ficaram “72 horas em sigilo”. O relatório da comissão do TPS de 2021 já recomendava dar maior publicidade ao boletim de urna.",
    ],
    proposta: "Publicar cada arquivo no catálogo no mesmo momento em que ele vai para o servidor, com data, versão e hash, e manter a interface de consulta igual à página do conjunto.",
    custo: "Baixo.",
    fontes: [{ caso: "dossie-pericial-independente" }, { texto: "TSE, relatório da Comissão Avaliadora do TPS 2021, recomendação 3.4" }] },
  // ---------------- E. auditoria
  { id: "E1", area: "E", origem: "ambos", decide: "TSE, partidos e entidades fiscalizadoras",
    titulo: "Publicar a cada eleição a conferência entre totalização, boletim, RDV e log de todas as seções",
    observado: [
      "Os boletins de 50.821 seções conferiram com os dados por seção, sem divergência, e os totais dos 5.757 municípios do sistema de divulgação conferiram com a soma das seções. Nos 861 logs lidos, os votos computados por cada urna conferiram com o comparecimento do boletim em 860 seções; a exceção é a seção de Teixeira de Freitas descrita na proposta C1. O TSE também publica o RDV de cada seção (arquivo rdv.dat), mas este painel não o conferiu.",
      "O dossiê conclui que, com ou sem voto impresso, a garantia vem de um procedimento de auditoria efetivamente executado, e que hoje a auditoria mais forte ao alcance de qualquer pessoa é somar os boletins.",
    ],
    proposta: "Publicar, depois de cada turno, um relatório de conferência de todas as seções: soma dos boletins contra a totalização, votos do RDV contra o boletim e votos computados no log contra o comparecimento, com o código usado, para que partidos, universidades e qualquer pessoa possam refazer.",
    custo: "Baixo: os arquivos já são públicos. O custo é de processamento e de manter o código.",
    fontes: [{ texto: "Arquivos de cada seção no site de resultados do TSE (boletim, RDV e log)", url: "https://resultados.tse.jus.br/oficial/ele2026/arquivo-urna/" }, { texto: "Dossiê de segurança da urna, seções 8.3 e 9 (autor, outubro de 2026)" }] },
  { id: "E2", area: "E", origem: "agenda", decide: "Congresso Nacional e TSE",
    titulo: "Discutir o voto impresso junto com a auditoria que o usaria",
    observado: [
      "O registro em papel conferido pelo eleitor não está em vigor: a Lei 13.165/2015 o previa, e o STF a suspendeu na ADI 5889, em 2018; a PEC 135/2019 foi rejeitada na Câmara em 2021. O dossiê resume os dois lados. A favor: um registro que não depende do software e que o próprio eleitor confere. Contra: risco ao sigilo (comprovante, ordem de impressão, manipulação da caixa), falhas de impressora, uma nova superfície de fraude física e custo. Imprimir sem uma recontagem por amostragem estruturada agrega custo sem agregar garantia.",
    ],
    proposta: "Tratar qualquer proposta de registro em papel junto com o procedimento de auditoria por amostragem que o usaria: regra de sorteio, tamanho da amostra, quem conta e como o resultado é publicado.",
    custo: "Depende da forma escolhida; o dossiê lista os riscos ao sigilo e à operação.",
    fontes: [{ texto: "Dossiê de segurança da urna, seção 8 (autor, outubro de 2026)" }] },
  // ---------------- F. segurança (agenda)
  { id: "F1", area: "F", origem: "agenda", decide: "TSE",
    titulo: "Avaliar, num programa complementar, o que o TPS de 2025 deixou de fora",
    observado: [
      "O edital do TPS de 2025 excluiu a identificação biométrica, a totalização (SISTOT) e o processamento depois do recebimento dos boletins, o acesso a servidores e bancos de dados, a geração de chaves, o ambiente de compilação, os lacres físicos, a negação de serviço e os ataques destrutivos. Excluir uma parte do teste não mostra que faltam controles nela, mas a deixa sem avaliação pública naquela edição.",
    ],
    proposta: "Um programa de avaliação para os itens excluídos, em ambiente segregado e com dados sintéticos, com o mesmo modelo do TPS: plano aprovado, acompanhamento, relatório público e teste de confirmação depois das correções.",
    custo: "Ambiente de homologação e equipe. A avaliação não precisa expor os segredos de produção.",
    fontes: [{ texto: "Edital do TPS 2025", url: PROP_EDITAL }] },
  { id: "F2", area: "F", origem: "agenda", decide: "TSE",
    titulo: "Permitir recompilar o código inspecionado e comparar com os programas carregados nas urnas",
    observado: [
      "Partidos, OAB, Ministério Público e universidades inspecionam o código-fonte em sala reservada, e o TSE publica os hashes dos programas assinados. O dossiê não encontrou, nos relatórios públicos, verificação independente de que os programas carregados são os que resultam de compilar o código inspecionado, e o edital do TPS de 2025 deixou o ambiente de compilação fora do teste. O dossiê considera esta a verificação de maior retorno contra alguém com acesso legítimo ao desenvolvimento.",
    ],
    proposta: "Documentar o ambiente de compilação e permitir que entidades fiscalizadoras recompilem o código e comparem os hashes com a lista oficial (teste T-01 do roteiro).",
    custo: "Exige que a compilação produza sempre o mesmo resultado, retirando dela o que muda a cada execução (datas, caminhos), ou que essas diferenças sejam documentadas.",
    fontes: [{ texto: "Dossiê de segurança da urna, seção 6, e roteiro de testes, T-01 (autor, outubro de 2026)" }] },
  { id: "F3", area: "F", origem: "agenda", decide: "TSE: edital do TPS",
    titulo: "Testar o sigilo do voto contra emanação eletromagnética a distância",
    observado: [
      "Testes anteriores trataram partes do problema: em 2019, um grupo ligou um osciloscópio aos circuitos do teclado e não conseguiu identificar as teclas; em 2022, a USP testou a porta de áudio sem achar vulnerabilidade; em 2023, um plano tentou capturar o vídeo do display por um divisor ligado ao cabo e terminou sem achados. O dossiê não encontrou teste da emanação captada a distância, sem contato com a urna, nem de variações de tempo e de consumo de energia durante as operações criptográficas. É um risco ao sigilo, não à contagem, e não deixaria rastro na urna.",
    ],
    proposta: "Testes T-04 e T-04b do roteiro: medir, em câmara blindada e em sala comum, se a emanação do display e do teclado permite distinguir candidatos a distâncias compatíveis com uma seção.",
    custo: "Instrumentação de laboratório. Se o ataque for viável, atinge um eleitor por vez e exige proximidade da cabine.",
    fontes: [{ texto: "TSE, relatório final do TPS 2019 e relatório de avaliação geral do TPS 2023 (plano 13)" }, { texto: "Dossiê de segurança da urna, seção 4 (autor, outubro de 2026)" }] },
  { id: "F4", area: "F", origem: "agenda", decide: "TSE: edital do TPS ou programa complementar",
    titulo: "Testar se uma falha induzida no hardware faz a urna aceitar software não assinado",
    observado: [
      "A urna verifica a assinatura de todo o software na inicialização. O dossiê aponta como cenário mais grave da injeção de falha (variação de tensão, de relógio ou pulso eletromagnético) fazer a urna pular essa verificação na bancada de um atacante, e não trocar votos durante a eleição, o que esbarra no acesso físico, na baixa confiabilidade do efeito e nas conferências por seção. Não encontrou teste público sistemático. O TPS de 2025 excluiu ataques destrutivos.",
    ],
    proposta: "Testes T-05 e T-06 do roteiro, em bancada, com urna e componentes de teste fornecidos pelo TSE e chaves que o TSE não usa em produção.",
    custo: "Risco de dano ao equipamento de teste. Exige autorização expressa e equipamento sobressalente.",
    fontes: [{ texto: "Dossiê de segurança da urna, seção 5 (autor, outubro de 2026)" }] },
  { id: "F5", area: "F", origem: "agenda", decide: "TSE: edital do TPS ou programa complementar",
    titulo: "Testar as portas, as mídias e a resistência a falhas de energia e temperatura",
    observado: [
      "O TPS de 2023 teve um plano de exploração pela porta USB. O dossiê propõe ampliar para a resposta da urna a mídias e dispositivos USB com dados malformados, a sequências de teclas fora do previsto e a falhas provocadas por energia instável ou temperatura, que não mudam voto, mas, se dirigidas a regiões de perfil eleitoral conhecido, teriam efeito político.",
    ],
    proposta: "Testes T-07, T-08 e T-11 do roteiro.",
    custo: "O edital do TPS de 2025 deixou a negação de serviço fora do teste; ela exige escopo próprio.",
    fontes: [{ texto: "Dossiê de segurança da urna, seção 6 (autor, outubro de 2026)" }] },
  { id: "F6", area: "F", origem: "agenda", decide: "TSE: programa complementar",
    titulo: "Testar a recepção e a totalização dos boletins",
    observado: [
      "Os TPS se concentraram historicamente na urna. O edital de 2025 deixou fora do teste a recepção e a totalização dos boletins (SISTOT). A defesa principal é que qualquer pessoa pode somar os boletins publicados, o que este painel fez sem encontrar divergência.",
    ],
    proposta: "Teste T-09 do roteiro: submeter boletins adulterados ou malformados ao software de recepção, em ambiente segregado, e conferir que são rejeitados; refazer a totalização a partir dos boletins públicos.",
    custo: "Ambiente de homologação com o software de recepção e de totalização.",
    fontes: [{ texto: "Edital do TPS 2025", url: PROP_EDITAL }, { texto: "Roteiro de testes, T-09 (autor, outubro de 2026)" }] },
  { id: "F7", area: "F", origem: "agenda", decide: "TSE",
    titulo: "Auditar a cadeia de custódia e o ciclo de vida das chaves",
    observado: [
      "Geração e guarda de chaves, lacração, custódia das mídias e das urnas e o procedimento de contingência dependem de pessoas com acesso legítimo, e o dossiê nota que falha de procedimento costuma ser mais fácil de explorar que falha de criptografia. Os TPS anteriores tiveram achados nessa área, corrigidos depois: em 2019, uma equipe da Polícia Federal recuperou, em pouco mais de um dia de trabalho, a senha de acesso ao gerenciador de dados e aplicativos da urna (GEDAI). O edital do TPS de 2025 deixou fora do teste a geração de chaves e os lacres físicos.",
    ],
    proposta: "Revisão documental e de processo (teste T-12) e auditoria do ciclo de vida das chaves em ambiente de teste (T-12b): geração, distribuição, armazenamento, rotação, revogação e separação de funções.",
    custo: "Acesso a normas e registros internos. Não exige expor chaves de produção.",
    fontes: [{ texto: "TSE, relatório final do TPS 2019" }, { texto: "Dossiê de segurança da urna, seção 6 (autor, outubro de 2026)" }] },
  { id: "F8", area: "F", origem: "agenda", decide: "TSE: procedimento da seção e edital do TPS",
    titulo: "Medir a dependência da conferência visual contra uma capa sobre a tela e o teclado",
    observado: [
      "Uma capa colocada sobre a tela e o teclado da urna, entre o que o eleitor vê e o que ele pressiona, escaparia da verificação de assinatura do software e da conferência do boletim, porque o software grava o que recebe das teclas reais. Para trocar votos sem o eleitor perceber, ela teria de reproduzir a tela de confirmação de todos os cargos (foto, nome, número e partido), ficar o dia inteiro sem que a mesa e os fiscais a notassem, e só escaparia do teste de integridade se o sorteio não escolhesse a urna afetada. Na variante com adesivos só nas teclas, a própria tela de confirmação revela a troca, porque mostra o candidato da tecla real.",
    ],
    proposta: "Teste T-17 do roteiro: medir quanto o sistema depende da observação da mesa e de o eleitor conferir a tela, e avaliar sinais de violação visíveis (moldura ou lacre sobre a tela e o teclado) e a orientação ao eleitor para conferir a tela antes de confirmar.",
    custo: "Baixo para a orientação ao eleitor. O edital do TPS de 2025 deixou os lacres físicos fora do teste.",
    fontes: [{ texto: "Dossiê de segurança da urna, seção 6, item 4 (autor, outubro de 2026)" }] },
];

function propEtiqueta(origem) {
  const [cls, txt] = PROP_ORIGEM[origem];
  return `<span class="etq ${cls}">${txt}</span>`;
}

function propFonte(f) {
  if (f.caso) {
    const c = (typeof INV_CASOS !== "undefined" ? INV_CASOS : []).find(x => x.id === f.caso);
    return `<a href="#investigando" data-ir-caso="${esc(f.caso)}">Investigando: ${esc(c ? c.titulo : f.caso)}</a>`;
  }
  return f.url ? `<a href="${esc(f.url)}">${esc(f.texto)}</a>` : esc(f.texto);
}

function propItem(p) {
  const obs = p.observado.map(t => `<p>${esc(t)}</p>`).join("");
  return `<article class="prop-item" id="prop-${p.id}">
    <div class="prop-cab"><h4><span class="prop-num">${p.id}</span> ${esc(p.titulo)}</h4>${propEtiqueta(p.origem)}</div>
    <dl class="prop-campos">
      <dt>O que se observou</dt><dd>${obs}</dd>
      <dt>Proposta</dt><dd><p>${esc(p.proposta)}</p></dd>
      <dt>Custo e efeito colateral</dt><dd><p>${esc(p.custo)}</p></dd>
      <dt>Quem decide</dt><dd><p>${esc(p.decide)}</p></dd>
      <dt>Fontes</dt><dd><ul>${p.fontes.map(f => `<li>${propFonte(f)}</li>`).join("")}</ul></dd>
    </dl>
  </article>`;
}

function propMontar() {
  const el = $("#prop-conteudo");
  if (el.dataset.feito) return;
  const linhas = PROP_ITENS.map(p => `<tr><td class="num">${p.id}</td><td><a href="#prop-${p.id}" data-prop="${p.id}">${esc(p.titulo)}</a></td><td>${propEtiqueta(p.origem)}</td><td>${esc(p.decide)}</td></tr>`).join("");
  el.innerHTML = `<div class="bloco"><h3>As ${PROP_ITENS.length} propostas</h3>
      <div class="tabela-wrap"><table class="prop-tabela"><thead><tr><th class="num">Nº</th><th>Proposta</th><th>Origem</th><th>Quem decide</th></tr></thead><tbody>${linhas}</tbody></table></div></div>` +
    PROP_AREAS.map(a => `<section class="prop-area" id="prop-area-${a.id}"><h3>${a.id}. ${esc(a.titulo)}</h3><p class="prop-intro">${esc(a.intro)}</p>
      ${PROP_ITENS.filter(p => p.area === a.id).map(propItem).join("")}</section>`).join("");
  el.querySelectorAll("a[data-prop]").forEach(a => a.addEventListener("click", e => {
    e.preventDefault(); $("#prop-" + a.dataset.prop).scrollIntoView({ behavior: "smooth", block: "start" });
  }));
  el.querySelectorAll("a[data-ir-caso]").forEach(a => a.addEventListener("click", e => {
    e.preventDefault(); e.stopPropagation();
    abrir("investigando");
    requestAnimationFrame(() => { const alvo = $("#caso-" + a.dataset.irCaso); if (alvo) alvo.scrollIntoView({ block: "start" }); });
  }));
  el.dataset.feito = "1";
}
