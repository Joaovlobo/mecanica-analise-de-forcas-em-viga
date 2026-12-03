# Validação analítica

Os dois exercícios usam a viga com balanço à esquerda, rolete A no interior e pino B na extremidade direita. O procedimento começa pelo diagrama de corpo livre, aplica o equilíbrio global e depois resolve os cortes e a flexão. [Tema 6](images/tema.png), [Aula 02, pp. 9–12 e 20–27](aulas/Aula%2002_Equil%C3%ADbrio%20dos%20corpos%20r%C3%ADgidos.pdf), [Aula 10, pp. 4–10](aulas/Aula%2010_Flex%C3%A3o.pdf).

Em ambos os casos, $x$ cresce da ponta livre para B e é medido em metros. Forças verticais positivas são ascendentes e momentos externos positivos são anti-horários. Ao isolar o corpo à esquerda de um corte, $V>0$ aponta para baixo na face do corte e $M>0$ produz concavidade para cima. O momento é contínuo nas posições das forças concentradas.

## Exercício 1 — Seção retangular, máximo no vão

Viga de 6 m com A em $x_A=2$ m e B em $x_B=6$ m. A seção tem $b=80$ mm e $h=120$ mm. As cargas descendentes são $P_1=4$ kN em $x=0{,}5$ m e $P_2=20$ kN em $x=4$ m.

### 1. Diagrama de corpo livre e equilíbrio

```text
             ↓ P₁ = 4 kN                      ↓ P₂ = 20 kN
  ───────────●─────────────────A──────────────●──────────────B── x
  0         0,5               2,0            4,0            6,0 m
                               ↑ R_A                         ↑ R_B
```

O rolete A fornece uma reação vertical. No pino B, $\sum F_x=0$ resulta em $B_x=0$. A força $P_1$ gera rotação anti-horária em torno de A, pois aponta para baixo e está à esquerda de A.

```math
\begin{aligned}
\sum M_A &= R_B(6-2)-4(0{,}5-2)-20(4-2)=0 \\
         &= 4R_B+6-40=0 \\
R_B &= 8{,}5\ \mathrm{kN} \\
\sum F_y &= R_A+8{,}5-4-20=0 \\
R_A &= 15{,}5\ \mathrm{kN}
\end{aligned}
```

### 2. Cortes e esforços internos

O equilíbrio da parte esquerda do corte fornece $V=\sum F_{y,i}$ e $M=\sum F_{y,i}(x-x_i)$, com $F_{y,i}$ assinado.

| Trecho (m) | Cortante (kN) | Momento (kN·m) |
|---|---:|---:|
| $0<x<0{,}5$ | $0$ | $0$ |
| $0{,}5<x<2$ | $-4$ | $-4(x-0{,}5)$ |
| $2<x<4$ | $-4+15{,}5=11{,}5$ | $-4(x-0{,}5)+15{,}5(x-2)=-6+11{,}5(x-2)$ |
| $4<x<6$ | $-4+15{,}5-20=-8{,}5$ | $-4(x-0{,}5)+15{,}5(x-2)-20(x-4)=17-8{,}5(x-4)$ |

Em $x=0$, $0{,}5$, $2$, $4$ e $6$ m, os momentos são $0$, $0$, $-6$, $17$ e $0$ kN·m. Como $dM/dx=V$, o momento é constante até $P_1$, decresce até A, cresce de A até $P_2$ e decresce até B. Em A e em $P_2$, $V$ muda de sinal por salto. O mínimo de $M$ é $-6$ kN·m em $x=2$ m. O máximo, também crítico em módulo, é $17$ kN·m em $x=4$ m.

### 3. Seção e tensão normal

A linha neutra passa pelo centroide $(40,60)$ mm, medido do canto inferior esquerdo. A área é $A=80\cdot120=9\,600$ mm². Para a tensão, convertemos o momento de kN·m em N·mm multiplicando por $10^6$. O resultado em N/mm² equivale a MPa.

```math
\begin{aligned}
I &= \frac{bh^3}{12}=\frac{80\cdot120^3}{12}=11\,520\,000\ \mathrm{mm^4}\\
c &= \frac{h}{2}=60\ \mathrm{mm}\\
\lvert\sigma\rvert_{\max} &= \frac{17\cdot10^6\cdot60}{11\,520\,000}=\frac{2125}{24}\ \mathrm{MPa}
\end{aligned}
```

Em $x=4$ m, $M>0$. De $\sigma=-My/I$ resultam $-88{,}54166667$ MPa na fibra superior, em compressão, e $+88{,}54166667$ MPa na inferior, em tração.

### 4. Comparação

| Grandeza | Analítico | Computacional | Erro relativo |
|---|---:|---:|---:|
| $R_A$ (kN) | 15,5 | 15,5 | 0% |
| $R_B$ (kN) | 8,5 | 8,5 | 0% |
| $V_{\max}$ (kN) | 11,5 | 11,5 | 0% |
| Posição de $V_{\max}$ (m) | $2<x<4$ | $2<x<4$ | Coincide |
| $V_{\min}$ (kN) | −8,5 | −8,5 | 0% |
| Posição de $V_{\min}$ (m) | $4<x<6$ | $4<x<6$ | Coincide |
| $V=0$ (m) | $0<x<0{,}5$ | $0<x<0{,}5$ | Coincide |
| Saltos de sinal de $V$ (m) | 2 e 4 | 2 e 4 | Coincide |
| $M_{\max}$ (kN·m) | 17 | 17 | 0% |
| Posição de $M_{\max}$ (m) | 4 | 4 | 0% |
| $M_{\min}$ (kN·m) | −6 | −6 | 0% |
| Posição de $M_{\min}$ (m) | 2 | 2 | 0% |
| $I$ (mm⁴) | 11 520 000 | 11 520 000 | 0% |
| $c$ (mm) | 60 | 60 | 0% |
| Tensão máxima absoluta (MPa) | $2125/24$ | 88,54166666666667 | < 10⁻¹²% |
| Posição da tensão máxima (m) | 4 | 4 | 0% |
| Fibras críticas | Superior em compressão, inferior em tração | Superior em compressão, inferior em tração | Coincide |

## Exercício 2 — Seção circular maciça, máximo no apoio A

Viga de 5 m, com A em $x_A=2$ m e B em $x_B=5$ m. A seção tem $d=120$ mm. As cargas descendentes são $P_1=12$ kN em $x=0$ m e $P_2=9$ kN em $x=4$ m.

### 1. Diagrama de corpo livre e equilíbrio

```text
  ↓ P₁ = 12 kN                             ↓ P₂ = 9 kN
  ●───────────────────A────────────────────●─────────B── x
  0                  2,0                  4,0       5,0 m
                      ↑ R_A                          ↑ R_B (sentido assumido)
```

A reação horizontal do pino é zero. O momento da carga no balanço supera, em módulo, o da carga no vão em relação a A.

```math
\begin{aligned}
\sum M_A &= R_B(5-2)-12(0-2)-9(4-2)=0 \\
         &= 3R_B+24-18=0 \\
R_B &= -2\ \mathrm{kN} \\
\sum F_y &= R_A+(-2)-12-9=0 \\
R_A &= 23\ \mathrm{kN}
\end{aligned}
```

O sinal de $R_B$ indica que a reação do pino aponta para baixo.

### 2. Cortes e esforços internos

Aplicamos os mesmos somatórios de força e momento à esquerda de cada corte.

| Trecho (m) | Cortante (kN) | Momento (kN·m) |
|---|---:|---:|
| $0<x<2$ | $-12$ | $-12x$ |
| $2<x<4$ | $-12+23=11$ | $-12x+23(x-2)=-24+11(x-2)$ |
| $4<x<5$ | $-12+23-9=2$ | $-12x+23(x-2)-9(x-4)=-2+2(x-4)$ |

Em $x=0$, $2$, $4$ e $5$ m, os momentos são $0$, $-24$, $-2$ e $0$ kN·m. Como $dM/dx=V$, a troca de sinal por salto em A produz o mínimo de $M=-24$ kN·m, também crítico em módulo. O máximo algébrico $M=0$ ocorre nas duas extremidades. $V$ é diferente de zero no interior dos três trechos.

### 3. Seção e tensão normal

O centroide é o centro do círculo. Sua distância aos extremos horizontal e vertical é de 60 mm. A área é $A=\pi d^2/4=3\,600\pi$ mm².

```math
\begin{aligned}
I &= \frac{\pi d^4}{64}=\frac{\pi\cdot120^4}{64}=3\,240\,000\pi\ \mathrm{mm^4}\\
c &= \frac{d}{2}=60\ \mathrm{mm}\\
\lvert\sigma\rvert_{\max} &= \frac{24\cdot10^6\cdot60}{3\,240\,000\pi}=\frac{4000}{9\pi}\ \mathrm{MPa}
\end{aligned}
```

Em $x=2$ m, $M<0$. De $\sigma=-My/I$ resultam $+141{,}47106053$ MPa na fibra superior, em tração, e $-141{,}47106053$ MPa na inferior, em compressão.

### 4. Comparação

| Grandeza | Analítico | Computacional | Erro relativo |
|---|---:|---:|---:|
| $R_A$ (kN) | 23 | 23 | 0% |
| $R_B$ (kN) | −2 | −2 | 0% |
| $V_{\max}$ (kN) | 11 | 11 | 0% |
| Posição de $V_{\max}$ (m) | $2<x<4$ | $2<x<4$ | Coincide |
| $V_{\min}$ (kN) | −12 | −12 | 0% |
| Posição de $V_{\min}$ (m) | $0<x<2$ | $0<x<2$ | Coincide |
| $V=0$ nos trechos | Nenhum | Nenhum | Coincide |
| Salto de sinal de $V$ (m) | 2 | 2 | 0% |
| $M_{\max}$ (kN·m) | 0 | 0 | Erro absoluto 0 |
| Posição de $M_{\max}$ (m) | 0 e 5 | 0 e 5 | Coincide |
| $M_{\min}$ (kN·m) | −24 | −24 | 0% |
| Posição de $M_{\min}$ (m) | 2 | 2 | 0% |
| $I$ (mm⁴) | $3\,240\,000\pi$ | 10 178 760,197630929 | < 10⁻¹²% |
| $c$ (mm) | 60 | 60 | 0% |
| Tensão máxima absoluta (MPa) | $4000/(9\pi)$ | 141,4710605261292 | < 10⁻¹²% |
| Posição da tensão máxima (m) | 2 | 2 | 0% |
| Fibras críticas | Superior em tração, inferior em compressão | Superior em tração, inferior em compressão | Coincide |

O erro relativo percentual é $100\lvert q_{\mathrm{comp}}-q_{\mathrm{analítico}}\rvert/\lvert q_{\mathrm{analítico}}\rvert$. Usamos erro absoluto quando a referência é zero e verificamos a igualdade das posições de pontos e intervalos. Os testes leem os mesmos dados dos botões da interface. [Dados dos exercícios](frontend/exercicios.json).
