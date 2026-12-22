# Privacidade e contribuições

[Início](../README.md)

A demonstração cria gráficos sintéticos no navegador. Os testes de QEMU geram entradas temporárias. É possível executar os exemplos sem conectar uma câmera e sem compartilhar arquivos pessoais.

## Antes de testar

1. Use uma cópia de trabalho separada. Mantenha a câmera desconectada e os arquivos originais fora da árvore pública.
2. Use apenas ferramentas de origem conhecida. Confira o código antes de executar e não rode os ensaios com privilégios administrativos.
3. O simulador tenta persistir configurações e tabelas personalizadas no armazenamento local do navegador. Em um computador compartilhado, use um perfil descartável e remova os dados da página ao terminar.

## Antes de publicar um relato

1. Reproduza o problema com Barras ou Rampa. Inclua sistema operacional, versões das ferramentas, passos, resultado esperado e resultado observado.
2. Prefira trechos curtos revisados. Remova nomes de usuário, e-mails, caminhos locais, chaves de acesso, números de série, dados de localização e identificadores de dispositivos.
3. Não anexe firmwares, despejos de memória, calibração, fotos, vídeos, faixas de áudio, LUTs proprietárias ou logs completos. Mesmo uma captura de tela pode revelar dados pessoais.
4. Confira a lista de arquivos com `git status --short`. Adicione somente os arquivos pretendidos e revise o conteúdo com `git diff --cached`. A lista de exclusões é uma precaução e não detecta segredos dentro de arquivos de texto.
5. Se algum dado confidencial estiver em um commit, não envie esse histórico. Faça uma cópia limpa e revise novamente. Se uma credencial já tiver sido publicada, revogue-a antes de tratar a remoção.

Mantenha os avisos de licença existentes nos fontes. Não inclua código ou material de terceiros sem autorização de distribuição.
