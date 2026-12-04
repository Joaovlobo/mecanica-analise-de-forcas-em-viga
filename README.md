# Análise de flexão de uma viga com balanço

[Acessar a calculadora no GitHub Pages](https://joaovlobo.github.io/mecanica-analise-de-forcas-em-viga/)

Ferramenta interativa do trabalho final de Mecânica dos Sólidos da UFC. A prancha mostra o esquema carregado, as reações de apoio, os diagramas de cortante e momento e a distribuição de tensão normal na seção crítica.

Os exercícios de validação seguem o Tema 6, com ponta livre em $x=0$, rolete A no interior e pino B na extremidade direita. A calculadora também aceita balanço à direita e posições livres. [Esquema do Tema 6](images/tema.png).

## Executar

Use uv, Python 3.14 e um navegador atual. O uv pode instalar a versão indicada em `.python-version` na primeira execução. [Instalação do uv](https://docs.astral.sh/uv/).

1. Abra um terminal na pasta do projeto.
2. Execute `uv run server.py`.
3. Abra [http://127.0.0.1:8000](http://127.0.0.1:8000) no navegador.
4. Clique em **Exercício 1** ou **Exercício 2** para carregar todos os dados de um caso e recalcular. Para simular outra viga, edite os apoios, as cargas e a seção. Em **Cargas distribuídas**, informe o peso próprio em kN/m ou a intensidade uniforme $w$ com início e fim em metros.
5. Leia as reações na **Prancha de cálculo** e os valores e posições dos extremos abaixo dos diagramas. Em **Seção e tensão de flexão**, confira a posição crítica e as tensões de tração e compressão em MPa. Abra **Passo a passo dos cálculos** para ver as substituições nas fórmulas.

Use `Ctrl+C` no terminal para encerrar.

Com Python 3.14 já instalado, `python server.py` também funciona. Se a porta estiver ocupada, execute `uv run server.py --porta 8080` e abra o endereço impresso. O servidor abre somente na interface local. Os gráficos, a interface e o cálculo usam arquivos locais e funcionam offline após a instalação do Python.

Ao editar os módulos Python, encerre o servidor com `Ctrl+C` e execute `uv run server.py` novamente para carregar os cálculos atualizados.

## GitHub Pages

A branch `gh-pages` reúne os arquivos publicados na raiz. O site carrega o motor Python no navegador com Pyodide e executa as mesmas funções da versão local. O carregamento inicial do Pyodide usa a internet. Para montar a branch a partir da `main`, copie o conteúdo de `frontend/` para a raiz da publicação, inclua a pasta `mecanica/` com os arquivos Python e use `publicacao/calculo.js` como `calculo.js`. Inclua um arquivo vazio `.nojekyll` na raiz.

## Imagens da aplicação

### Revisão de momento fletor

![Revisão interativa que relaciona o momento fletor, a curvatura da viga e a inclinação do diagrama](images/site-revisao.png)

### Diagramas do Exercício 1

![Esquema de cargas e apoios, diagramas de cortante e momento e posições dos extremos do Exercício 1](images/site-diagramas-exercicio-1.png)

### Seção crítica do Exercício 2

![Seção circular em x igual a 2 m, com 141,47 MPa de tração na fibra superior e compressão de mesmo módulo na inferior](images/site-flexao-exercicio-2.png)

## Convenções adotadas

- **Posições dos apoios.** No modo balanço à esquerda, $x_B=L$ e $0\leq x_A<L$. No modo balanço à direita, $x_B=0$ e $0<x_A\leq L$. Quando A e B ocupam as duas pontas, a viga fica biapoiada, com balanço de comprimento zero. Em posições livres, A e B podem ocupar qualquer ponto de $0$ a $L$, desde que tenham posições distintas.
- **Equilíbrio externo.** Forças ascendentes e momentos anti-horários são positivos. As cargas $P_i$ têm intensidade positiva em kN e apontam para baixo. As reações $R_A$ e $R_B$ são assinadas. A reação horizontal do pino é zero para esse carregamento.
- **Método das seções.** $V>0$ aponta para baixo na face direita do corte. $M>0$ produz concavidade para cima e comprime a fibra superior.
- **Cargas distribuídas.** O peso próprio é um valor uniforme de 0 a $L$. Cada carga $w$ adicional atua para baixo em um trecho com $0\leq\text{início}<\text{fim}\leq L$. Nas sobreposições, as intensidades se somam. No equilíbrio global, a resultante de cada carga uniforme é o produto da intensidade pelo comprimento carregado, aplicado no centro do trecho.
- **Diagramas.** Valores positivos são traçados acima do eixo. Em cada trecho, $dV/dx=-w$ e $dM/dx=V$. Sob $w$ constante, $V$ é linear e $M$ é parabólico. Nos saltos, o cortante tem valores laterais. O gráfico distingue zeros de $V$ de trocas de sinal por salto.
- **Tensão de flexão.** A distribuição é $\sigma=-My/I$, com $y$ positivo acima da linha neutra. A seção constante pode ser quadrada, retangular ou circular maciça. A aplicação usa $x$ em m, $V$ em kN, $M$ em kN·m, dimensões da seção em mm, $I$ em mm⁴ e $\sigma$ em MPa. Na fórmula, 1 kN·m vale $10^6$ N·mm e 1 N/mm² vale 1 MPa.

A análise usa a teoria elástica linear da flexão, com seção plana e distribuição linear de tensão. Os apoios são idealizados. O pino ideal pode fornecer reação vertical para baixo, como no segundo exercício.

## Como a aplicação calcula

O navegador envia os dados do formulário ao servidor local. O servidor chama `analisar_entrada`, que valida os dados e coordena a resolução em três etapas.

1. **Reações de apoio.** O código toma momentos em A para calcular $R_B$ e em B para calcular $R_A$. Nesse equilíbrio global, cada carga uniforme é representada pela força resultante no centro do trecho carregado.
2. **Cortante e momento.** Apoios, cargas pontuais e limites de cargas distribuídas dividem a viga em trechos. O código aplica o equilíbrio em um lado do corte. Para encontrar os extremos, compara os valores nas fronteiras e avalia também o momento onde o cortante cruza zero dentro de um trecho.
3. **Tensão de flexão.** Para as seções constantes e simétricas disponíveis, o maior $\lvert M\rvert$ localiza a seção crítica. O código calcula $\sigma=-My/I$ no topo e na base. O sinal indica tração ($\sigma>0$) ou compressão ($\sigma<0$).

`relatorio.py` monta as equações com os valores substituídos. A interface desenha os diagramas com os resultados retornados pelo Python. [Entrada do cálculo](mecanica/analisador.py#L17), [gráficos](frontend/desenho.js)

## Organização do código

Os dados e os resultados são dicionários, ou seja, valores organizados por nome. Por exemplo, `reacoes["ra"]` é a reação vertical em A e `trecho["momento_fim"]` é o momento na extremidade direita daquele trecho.

| Caminho | Responsabilidade |
|---|---|
| [mecanica/analisador.py](mecanica/analisador.py) | Sequência da análise, propriedades da seção e tensão de flexão |
| [mecanica/estatica.py](mecanica/estatica.py) | Validação da viga, reações, cortes e extremos de cortante e momento |
| [mecanica/relatorio.py](mecanica/relatorio.py) | Substituição dos valores nas equações exibidas em **Passo a passo dos cálculos** |
| [frontend/](frontend/) | Formulário, exercícios em JSON, prancha quadriculada e desenhos SVG |
| [server.py](server.py) | Servidor local da biblioteca padrão com uma rota de cálculo |
| [tests/test_validacao.py](tests/test_validacao.py) | Comparação dos presets com a resolução analítica e testes de borda |
| [images/](images/) | Capturas da aplicação e esquema do tema |

## Validação

| Exercício | $R_A$ (kN) | $R_B$ (kN) | Momento crítico (kN·m) | $\lvert\sigma\rvert_{\max}$ e posição |
|---|---:|---:|---:|---|
| 1 · Seção retangular | +15,5 | +8,5 | +17 | 88,54 MPa em $x=4$ m |
| 2 · Seção circular maciça | +23 | −2 | −24 | 141,47 MPa em $x=2$ m, sobre o apoio A |

O momento crítico é o momento de maior módulo. As soluções detalhadas, as posições dos extremos e os erros relativos estão no relatório de validação. [Validação analítica (PDF)](VALIDACAO_ANALITICA.pdf)

```bash
uv run python -m unittest discover -s tests -v
```

Os testes leem os mesmos dados dos botões da prancha. A comparação numérica usa tolerâncias absoluta e relativa de $10^{-12}$ nas unidades de saída.
