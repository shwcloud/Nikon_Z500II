# Da pergunta de vídeo ao teste de inicialização

[Início](../README.md) · [Experimentos no QEMU](QEMU.md)

Os resultados abaixo resumem a pesquisa de laboratório. Os ensaios com imagens de câmeras dependem de material que não faz parte da distribuição pública. As etapas com padrões sintéticos podem ser repetidas sem esses arquivos.

| Fase | Procedimento e motivo | Resultado e limite |
|---|---|---|
| 1. Inventário | Separar versões por modelo e verificar SHA-256 antes da leitura. | Uma identificação por versão evita comparar dois arquivos diferentes como se fossem iguais. |
| 2. Estrutura | Comparar intervalos de arquivo e distinguir semelhança de bytes de equivalência funcional. | Os nomes das regiões internas continuam hipóteses. Um offset no arquivo não é um endereço de memória. |
| 3. Visor | Processar luminância de 10 bits em ARM64 e calcular máscaras separadas. | A bancada genérica reproduz False Color e waveform. [Repetir](QEMU.md#2-validar-o-monitor-arm64). |
| 4. Caminho do vídeo | Comparar arquivos, metadados e componentes de emuladores de referência. | As pistas sobre cor, Bayer e gravação ainda não identificam as funções responsáveis dentro da Z50 II. |
| 5. Cor | Aplicar a hipótese de entrada N-Log e transformar RGB linear em REDWideGamutRGB e Log3G10. | O [DCTL](COR.md) permite trabalhar no computador com uma entrada já linearizada. Faltam medições para calibração. |
| 6. RAW e ProRes | Testar dados Bayer sintéticos e estudar a estrutura de arquivos de vídeo. | A conversão de material já gravado não prova acesso aos dados do sensor antes do processamento. |
| 7. Placa de teste | Separar entrada, fila e saída em RAM virtual. | A placa z50ii-lab exercita uma hipótese funcional com registros de teste. |
| 8. Temporização | Alimentar uma fila de três posições e comparar a saída de cor com o visor ligado e desligado. | A bancada permite detectar perdas. O tempo no computador não mede a vazão do EXPEED 7. |
| 9. Picos | Comparar uma amostra central e o máximo do bloco na redução de resolução. | O máximo preserva alertas pontuais, mas pode ampliar a área visual assinalada. |
| 10. MOV | Calcular posições dos pacotes de vídeo e áudio e comparar com tabelas de contêiner. | A organização dos dados pôde ser reproduzida em memória. Essa etapa não codifica vídeo. |
| 11. Reinício e áudio | Exercitar reset e montagem HEVC com PCM. | A codificação ocorreu no computador. O convidado montou os dados em RAM virtual. |
| 12. Interface | Separar controles de perfil, exposição, guias e reprodução. | A edição pública usa padrões calculados localmente. O HTML não inicializa a máquina virtual. |
| 13. Inicialização | Comparar o nível solicitado pelo QEMU com o valor lido pela própria CPU virtual. | Uma correção em duas compilações de referência alinhou as leituras em EL1. Ainda não há boot demonstrado da Z50 II. |

## O que ainda falta

As atualizações C1.10 e C1.11 da Z50 II não apresentaram literalmente os 12 marcadores pesquisados, entre eles os cabeçalhos ELF, ARM64 Image, FDT e NISI. Essa observação diz respeito aos pacotes examinados. Ela não permite concluir quais sistemas existem na câmera.

O próximo marco é obter evidência independente da imagem de partida do modelo, do estado de reset e do mapa de memória. Até essa confirmação, os resultados das máquinas Z6 III e Zf devem permanecer separados dos resultados da Z50 II.

Para contribuir, prefira um teste com dados gerados, versão das ferramentas, resultado esperado e resultado observado. [O que remover antes de enviar](PRIVACIDADE.md).
