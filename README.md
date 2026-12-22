# Nikon Z50 II · Cinema Tools

Projeto independente de pesquisa sobre monitoramento de exposição, cor e processamento de vídeo. A pergunta central é se podemos mudar o que o operador vê no visor sem alterar a imagem entregue ao gravador.

**O que funciona hoje** — um simulador de menu offline e testes de processamento ARM64 no QEMU com entradas sintéticas. O firmware original da Z50 II ainda não iniciou no emulador. Este repositório não oferece atualização para instalar na câmera.

[Experimentar o visor](#1-experimentar-o-visor) · [Rodar os testes](#2-rodar-os-testes) · [13 fases da pesquisa](docs/FASES.md) · [Cor e DCTL](docs/COR.md) · [QEMU](docs/QEMU.md) · [Privacidade](docs/PRIVACIDADE.md)

## 1. Experimentar o visor

1. No GitHub, abra **Code → Download ZIP** e descompacte a pasta. Se preferir usar Git, execute os comandos abaixo.
2. Abra **simulator/index.html** no Chrome. Mantenha os arquivos JS e CSS ao lado do HTML. A página funciona offline e gera as imagens no próprio navegador.
3. Escolha **Barras** ou **Rampa** abaixo do LCD. Inicie a reprodução e pause onde quiser medir a exposição.
4. Ative **False Color**, ligue **Waveform** e troque a LUT. Observe que as cores de alerta e a distribuição da forma de onda permanecem iguais no mesmo quadro.
5. Desligue False Color, abra **Zebra → Personalizar** e ajuste o limiar. Com 90%, a indicação começa no código 921 de 1023.
6. Use **Salvar ajuste** para guardar uma configuração e **Restaurar** para recuperá-la ou retornar ao padrão. Se o navegador bloquear a memória local, os ajustes valem somente durante a sessão.

```sh
git clone https://github.com/shwcloud/Nikon_Z500II.git
cd Nikon_Z500II
```

| Controle | Atalho | Efeito |
|---|---|---|
| Fn1 | 1 | Alterna False Color |
| Fn2 | 2 | Alterna a visualização com LUT |
| DISP | D | Alterna waveform, tela limpa e dados |
| i ou MENU | I ou M | Abre ou fecha o menu no visor |
| Seletor e OK | Setas, Enter e Esc | Navega, confirma e volta |
| LCD ou EVF | V | Alterna a traseira e o visor ampliado |
| Reprodução | Espaço com a página em foco | Inicia ou pausa a animação de teste |

O menu inclui guias de enquadramento e desqueeze. O indicador SIM ilustra uma fila de três posições. As curvas do navegador são didáticas. A página não controla o QEMU, mede a câmera ou grava vídeo.

## 2. Rodar os testes

Execute na raiz do projeto. Para começar, basta Python 3.10 ou superior. Os seis testes verificam os dados sintéticos de inicialização e os controles de validação. Eles não exigem câmera, compilador ou QEMU.

```sh
python3 -B -m unittest discover -s scripts -p 'test_*.py' -v
```

Os próximos ensaios são independentes. Escolha o que corresponde às ferramentas disponíveis no computador.

| Ensaio | Ferramentas adicionais | Comando |
|---|---|---|
| Visor, atalhos, ajustes e toque simulado | Node.js, Playwright acessível pelo Node e Chrome | `node scripts/check_simulator.cjs` |
| CPU ARM64, serial e snapshot | QEMU AArch64 com TCG e qemu-img | `python3 -B scripts/test_qemu_trace.py` |
| False Color, zebra e waveform em ARM64 | QEMU AArch64, Clang com alvo AArch64 e NumPy | `python3 -B scripts/virt_monitor.py` |
| Segundo estágio em CPU3 | Builds específicos da Z6 III e da Zf, dtc e fdtget | [Procedimento avançado](docs/QEMU.md#3-testar-a-transferência-entre-núcleos) |

## 3. Entender os resultados

| Recurso | Evidência de laboratório | Limite |
|---|---|---|
| False Color e zebra | O teste compara cada ponto da máscara com uma referência Python | A disponibilidade de um plano equivalente na câmera continua em aberto |
| N-Log e Log3G10 | Transformação experimental de cor e prévia sintética | Os perfis não caracterizam o sensor da Z50 II |
| HEVC e PCM | Ensaios com codificação no computador e montagem em memória virtual | O menu público não é um gravador |
| ProRes, N-RAW e RED RAW | Estudo de arquivos e formatos | Sem implementação de gravação interna |
| Boot Nikon | Dois estágios de teste executados em modelos de referência | Nenhum sistema Nikon foi iniciado na Z50 II |

A versão pública reúne código próprio selecionado e roteiros reproduzíveis. Os arquivos em [monitor](monitor/) incluem experimentos de diferentes fases. Alguns dependem de uma placa virtual específica. Consulte o [mapa dos componentes](docs/QEMU.md#4-localizar-o-código) antes de tentar compilá-los.

Os testes funcionam com a câmera desconectada. Mantenha firmware, vídeos, LUTs comerciais, dados de calibração e registros pessoais fora do repositório. As marcas citadas identificam os equipamentos e formatos estudados. O projeto não tem vínculo oficial com os fabricantes.
