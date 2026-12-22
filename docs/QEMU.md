# Roteiro de emulação

[Início](../README.md) · [Pesquisa por fase](FASES.md)

Há três experiências independentes. A primeira verifica o emulador genérico. A segunda executa o monitor de exposição. A terceira exige máquinas de pesquisa específicas e testa a passagem entre dois programas próprios. Nenhuma precisa de arquivos de câmera.

## 1. Verificar a máquina genérica

Em um ambiente com Python 3, QEMU para AArch64 e qemu-img, execute a partir da raiz do projeto.

```sh
qemu-system-aarch64 --version
qemu-img --version
python3 -B scripts/test_qemu_trace.py
```

O teste cria uma imagem virtual temporária para um snapshot. A CPU Cortex-A53 emulada escreve a letra A na porta serial virtual. O script verifica a escrita, a instrução executada e o retorno do contador de programa ao restaurar o snapshot. Espere ver `UART=A` e `Snapshot restored PC=0x40200000`. O endereço pertence ao cenário virt.

Se a VM não iniciar, confirme se o executável oferece a máquina virt e aceleração TCG. Se apenas a verificação do evento falhar, confira se o build fornece o evento de rastreamento memory_region_ops_write e se o formato do registro mudou.

## 2. Validar o monitor ARM64

Além de QEMU, o ensaio requer NumPy e Clang com suporte ao alvo aarch64-none-elf. O código C roda na CPU virtual e o Python verifica a saída no computador.

```sh
clang --version
python3 -c "import numpy; print(numpy.__version__)"
python3 -B scripts/virt_monitor.py
```

1. O script compila [virt.c](../monitor/virt.c) e confere a seção de código do objeto ARM64.
2. Gera quatro planos de 640 × 360 que cobrem os 1.024 códigos de luminância.
3. Carrega código e dados em memória virtual, inicia o convidado e aguarda a resposta pela UART.
4. Confere cada ponto de False Color e zebra nos limiares 0, 921 e 1023. Compara também as contagens da forma de onda com o cálculo independente em Python.
5. Repete com o visor desligado e verifica a recusa de um limiar inválido e de uma amostra fora de dez bits. A entrada e as guardas de memória precisam permanecer intactas.

A mensagem final começa com `OK: 1024 códigos`. A rejeição de relocações indica que o compilador gerou um objeto diferente do previsto. Preserve essa verificação e registre a versão do compilador.

## 3. Testar a transferência entre núcleos

Este experimento é opcional. O QEMU genérico dos passos anteriores não contém os tipos de máquina abaixo. Referências de terceiros usadas na bancada com QEMU 10.2.4, em revisões específicas, sem distribuir seus executáveis ou cópias de código aqui.

| Máquina | Projeto de referência | Revisão estudada |
|---|---|---|
| nikon-z63 | [WonderLantern/z63-qemu](https://github.com/WonderLantern/z63-qemu) | `25871258722c5cc4888e1c15bc51d98869ba30fc` |
| nikon-zf | [WonderLantern/zf-qemu](https://github.com/WonderLantern/zf-qemu) | `e673d38` |

### Preparar o ensaio

Use um build local de confiança correspondente à máquina, mais os utilitários dtc e fdtget. Confira os tipos disponíveis com a opção `-machine help`. Verifique a procedência do build antes de executá-lo. Registre o SHA-256 esperado ao compilar e guarde-o separadamente. A comparação de hash detecta mudanças posteriores.

Nos exemplos abaixo, defina QEMU_Z63 e QEMU_ZF com os caminhos dos executáveis e SHA_Z63 e SHA_ZF com seus respectivos hashes de referência. ZF_BOARD aponta para o arquivo hw/arm/nikon-z63.c da árvore integrada da Zf. A implementação Zf verifica a revisão desse fonte antes de ler o cabeçalho estático do modelo.

```sh
python3 -B scripts/phase13_boot.py --help

python3 -B scripts/phase13_boot.py --model nikon-z63 \
  --qemu "$QEMU_Z63" --sha256 "$SHA_Z63" --expect-el 1

python3 -B scripts/phase13_boot.py --model nikon-zf \
  --qemu "$QEMU_ZF" --sha256 "$SHA_ZF" --zf-board "$ZF_BOARD" --expect-el 1
```

### Entender o resultado

A CPU0 publica um sinal em RAM virtual. A CPU3 recebe o endereço da árvore de dispositivos em X0 e deve começar com X1 a X3 zerados. O programa sintético lê CurrentEL em X4, o primeiro campo da árvore em X5 e deixa uma marca de conclusão em X6. O teste também verifica se um sinal diferente mantém a CPU3 em espera durante a janela observada. A execução usa arquivos temporários, sem rede ou discos de câmera.

Na bancada original, o monitor do QEMU reportou EL1h após a partida, mas a instrução executada pela CPU3 leu 0xC, correspondente a EL3. Para reproduzir especificamente essa divergência nos builds antigos, use `--expect-el 3`. Com essa opção, OK significa que a divergência esperada foi observada.

O contrato local de arm_emulate_firmware_reset atribui ao chamador o recálculo dos indicadores do tradutor. [phase13_build.py](../scripts/phase13_build.py) mostra a alteração proposta em uma cópia do fonte da placa. Ele envia o texto resultante para a saída padrão. Em um diretório de trabalho descartável, use um arquivo de saída novo e revise a diferença.

```sh
python3 -B scripts/phase13_build.py "$ZF_BOARD" > nikon-z63-proposta.c
diff -u "$ZF_BOARD" nikon-z63-proposta.c
```

A proposta chama arm_rebuild_hflags após a transição em TCG. Para comparar, compile uma árvore de trabalho independente com a alteração segundo o projeto de referência e guarde o novo hash do executável. Na Zf, mantenha ZF_BOARD apontando para o fonte de referência original usado na leitura do cabeçalho. Repita o teste com `--expect-el 1`. Nas duas cópias da bancada, X4 passou a 0x4 e a leitura coincidiu com EL1h.

Ao todo, quatro builds e 24 cenários foram testados, com 16 recusas esperadas, quatro esperas e quatro partidas. O segundo estágio é um programa curto de teste com um marcador gzip. Não contém o sistema operacional Nikon nem Linux. Esses resultados não estabelecem o mapa de memória da Z50 II.

## 4. Localizar o código

| Componentes em [monitor](../monitor/) | Finalidade |
|---|---|
| virt.c e parade.c | Medição de exposição e análise de canais RGB |
| phase5.c, phase6_bayer.c e z63_scanout.c | Experimentos de cor, Bayer e visor na referência virtual |
| z50ii_lab.c e phase7.c | Placa funcional de laboratório e convidado |
| z50ii_timed.c, phase8*.c e phase9*.c | Fila temporizada, transformação e picos |
| z50ii_movie.c, z50ii_av.c, phase10.c e phase11.c | Organização de pacotes, áudio e reinício |

O roteiro genérico compila virt.c. Os demais arquivos são fontes de pesquisa para consulta, ligados a cenários próprios. A publicação não inclui todos os orquestradores privados de vídeo ou uma receita universal para compilar essas placas. Nenhum endereço de ensaio deve ser usado como endereço de uma câmera.
