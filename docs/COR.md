# Exposição e cor

[Início](../README.md) · [DCTL](../plugins/Linear2020_to_RWG_Log3G10.dctl)

## Como ler o visor

A página gera valores de teste entre 0 e 1023. Cada ponto recebe uma cor de acordo com o código de entrada. Esse cálculo ocorre antes das curvas de prévia. Pause a animação para comparar o mesmo quadro. Se a zebra também estiver ligada, as listras aparecem por cima da paleta.

| Código mínimo | Cor | Código mínimo | Cor |
|---|---|---|---|
| 0 | Violeta | 614 | Cinza |
| 52 | Azul escuro | 768 | Amarelo |
| 205 | Azul | 921 | Laranja |
| 410 | Turquesa | 1003 | Vermelho |

A zebra usa o inteiro mais próximo de 1023 × percentual / 100. A forma de onda agrupa as intensidades por coluna. A legenda Y indica a fração de pontos no limiar ou acima dele. Não interprete essa fração como uma medida de saturação do sensor.

O menu permite selecionar um arquivo .cube 3D local com domínio de 0 a 1 e de 2 a 65 pontos por eixo, até 20 MB. A interpolação trilinear trabalha na prévia de 8 bits. O navegador pode armazenar a tabela ao salvar ajustes. Use somente arquivos que tenha direito de usar.

## Usar o DCTL em uma cópia de teste

1. Verifique se o aplicativo de cor aceita DCTL. Guarde uma versão da sequência sem o efeito para comparação.
2. Converta a entrada para **RGB linear de cena com primárias Rec.2020, branco D65 e cinza de 18% em 0,18**. Essa condição é essencial. Uma gravação N-Log ainda requer a transformação de entrada apropriada.
3. Aplique o arquivo Linear2020_to_RWG_Log3G10.dctl em um estágio separado. Ele aplica uma matriz RGB e a curva Log3G10. O resultado esperado é REDWideGamutRGB com Log3G10.
4. Para assistir em uma tela Rec.709, use depois uma transformação de saída compatível. Verifique se o gerenciamento automático de cor já a executa antes de adicionar outra.
5. Compare uma escala de cinza e uma carta de cores sob luz controlada. Observe os neutros e as altas luzes. Preserve o original e documente as condições antes de avaliar o resultado.

O DCTL não decodifica RAW, não corrige exposição e não substitui uma caracterização espectral do sensor. As curvas ilustrativas em [charts.js](../simulator/charts.js) servem ao teste do menu. Elas não são LUTs oficiais.
