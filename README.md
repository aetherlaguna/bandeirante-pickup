# Toyota Bandeirante Pack para Dirt Town

O pack inclui a modelagem preliminar do jipe curto, da pickup e da oficina móvel. Abra [a cena editável no Blender](models/bandeirante-modelos.blend) para inspecionar as três coleções. O gerador `blockout.py` compartilha a frente, a cabine básica e a roda entre as variantes. A oficina tem um marcador de posicionamento para o futuro spawner.

A modelagem externa usou as fotos locais em `references/fotos-bandeirante/`. O jipe de 1991 orientou a capota rígida e as janelas traseiras. A pickup de 1990 orientou a frente e a caçamba. As fotos do chassi com carroceria orientaram o baú da oficina. As proporções são aproximadas e o interior ainda está esquemático.

## Pré-requisitos

- Python 3.11 ou superior para as verificações.
- Blender 4.5 LTS para gerar a cena e os GLBs. Se o Blender estiver fora do PATH, substitua `blender` pelo caminho de `blender.exe`.

## Gerar e testar

Execute na raiz do repositório. Escolha caminhos de saída novos.

```powershell
python -B blockout.py --check
blender -b --factory-startup --python-exit-code 1 --python blockout.py -- bandeirante-blockout.blend
blender -b --factory-startup --python-exit-code 1 --python export_glb.py -- export
python -B test_export_glb.py export
python -B build_native_pack.py export toyota_bandeirante
```

O exportador gera `jipe_curto.glb`, `pickup.glb` e `oficina_movel.glb`. Cada GLB contém `shell` e uma roda esquerda reutilizável (`wheel`), com Y para cima e +Z para a frente. O marcador `spawn_point` da oficina fica no chão atrás da carroceria. O exportador usa os nomes de materiais do empacotador conforme a [documentação técnica do conversor da comunidade](https://github.com/veilednet/DirtTownModLoader/blob/main/tools/dt_glb.py).

## Integração com Dirt Town

O gerador monta um pacote nativo de formato 2 com as três malhas DIGM v4, o manifesto e as configurações de chassi, suspensão e tração. O rig vincula quatro cópias da roda a partir da convenção do Jeep Cherokee Overland, disponível em `references/`. As medidas e os parâmetros de direção são provisórios.

Copie a pasta `toyota_bandeirante` inteira para o diretório indicado no menu **Mods** do Dirt Town e selecione **Recarregar**. Na Steam, esse diretório fica em `%APPDATA%\Dirt Town\<perfil>\mods`. As três variantes aparecem na estação avançada. O protótipo atual não inclui imagens para a estação, áudio próprio ou lógica para o spawner da oficina. [Guia de instalação de veículos nativos](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/OFFICIAL_MODS.md).

Para checar o pacote antes de instalar, use `python dt_check.py toyota_bandeirante` com o [validador da comunidade](https://github.com/veilednet/DirtTownModLoader/blob/7653d79ff501c0e88edff5205520a8619ce104fa/tools/dt_check.py).

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Rodar a validação dos esboços e gerar a cena | Três variantes válidas e um arquivo `.blend` | Confirmado no Blender 4.5.16 LTS |
| Exportar os três GLBs e rodar o teste Python | Rodas centradas, carroceria com a frente em +Z e marcador exclusivo da oficina | Confirmado para as três variantes |
| Renderizar a carroceria atual e inspecionar as malhas | Três variantes distintas, com malhas fechadas e faces orientadas para fora | Confirmado no Blender 4.5.16 LTS |
| Gerar o pacote nativo com a carroceria atual | O validador lê o manifesto, as malhas e as configurações das três variantes | Confirmado com `dt_check.py` |
| Montar o pacote, instalar na pasta de mods e recarregar | O jogo aceita o manifesto e registra os três veículos na estação | Confirmado no Dirt Town 0.2.0, build Steam 27366926, para a versão anterior da carroceria. A versão atual ainda precisa de teste no jogo |
| Colocar cada variante no mapa e testar direção, marcha à ré e freio | Os três veículos aparecem e respondem aos controles | Pendente |
| Acionar o spawner da oficina com espaço livre atrás | O veículo escolhido aparece uma vez em área livre | Pendente |

## Revisão local do Bandeirante 1962 convertido do FS25

O código da revisão está neste repositório. O pacote convertido e as imagens de diagnóstico ficam locais. A arte do mod FS25 é creditada a CCM e TonySolis.

Para gerar a versão 3 a partir do pacote local v2, indique uma pasta de destino nova. O comando preserva a origem e mantém os identificadores do veículo e das rodas.

```powershell
python -B revise_fs25_port.py C:\caminho\pacote-v2 bandeirante_1962_fs25_local
python dt_check.py bandeirante_1962_fs25_local
```

A posição da câmera subiu 12 cm. As faces dos dois retrovisores agora usam o material nativo de espelho, e as portas têm uma vedação interna na junção traseira. Consulte os [slots de materiais da malha DIGM](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/MODELS.md#4-colours-and-materials).

A afinação de estabilidade baixou o centro de massa em 20 cm, modificou as caixas de colisão, aumentou a rigidez e o amortecimento da suspensão e reduziu a aderência lateral, o ângulo e a velocidade do esterço. O limite passou de 108 para aproximadamente 79 km/h. São parâmetros de jogo para teste.

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Gerar a revisão a partir do v2 e rodar o validador | Manifesto v3 aceito, quatro rodas e 192 triângulos no material de espelho | Confirmado com o validador e a leitura da malha DIGM |
| Entrar na cabine, olhar para os retrovisores e para trás das portas | Ponto de vista mais alto, reflexo nos retrovisores e frestas vedadas | Teste no jogo pendente |
| Repetir a mesma curva e a mesma travessia de terreno inclinado com a versão 3 | Menos inclinação e menor tendência de capotamento nas mesmas condições | Teste no jogo pendente |

## Revisão v4 do Bandeirante 1962

A suspensão passou a 1,35 Hz, com amortecimento de 0,78 e curso configurado de 21,5 cm entre os limites. O Bandeirante de caçamba e o Posto de Apoio usam a mesma suspensão. O posto leva um módulo fixo modelado para a caçamba, com portas e janelas representadas na malha. Ele pode rebocar a estação avançada original pelo engate traseiro. O módulo não executa spawn de veículos.

- **M** aciona a buzina e **T** acopla ou desacopla o reboque. **O/I** controlam a hidráulica de reboques compatíveis. Os olhais para corrente ficam na dianteira e na traseira.
- A estação oferece o Bandeirante verde e as versões azul, vermelha e areia. A carroceria e o teto são áreas de pintura separadas, e o módulo tem uma área própria. A repintura pelo menu nativo do jogo não foi confirmada. Para escolher outra cor de fábrica no gerador, use `--body-color RRGGBB` e `--roof-color RRGGBB`.
- O motor usa quatro amostras e a partida decodificadas do ZIP original de CCM/TonySolis. A buzina é sintetizada pelo script. As amostras e as malhas convertidas ficam no pacote local.

Com Python 3.11+, FFmpeg e o ZIP original, gere a v4 a partir de uma cópia do pacote local v3. Use uma pasta nova como destino.

```powershell
python -B revise_fs25_v4.py pacote-local-v3 bandeirante_1962_fs25_local --fs25-zip FS25_ToyotaBandeirantes1962_ByTonySolis.zip --ffmpeg ffmpeg.exe
python dt_check.py bandeirante_1962_fs25_local
```

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Validar o pacote, os WAVs e as duas malhas | Cinco itens válidos, seis WAVs PCM mono e áreas de pintura vinculadas | Confirmado fora do jogo |
| Abrir a estação e selecionar o Posto de Apoio ou uma das três pinturas | O catálogo distingue as variantes e o contêiner aparece na caçamba do Posto de Apoio | Geometria e miniaturas conferidas. Catálogo em jogo pendente |
| Ligar o motor, acelerar e pressionar `M` | Partida, variação de som com o giro e buzina | Teste em jogo pendente |
| Prender uma corrente nos dois olhais e usar `T` com um reboque alinhado | A corrente prende e o reboque engata e desengata | Teste em jogo pendente |
| Repetir o mesmo trecho irregular com a v3 e a v4 | A v4 absorve mais a irregularidade na mesma velocidade | Teste em jogo pendente |

## Revisão v5 do Bandeirante 1962

O item principal, agora chamado **Bandeirante 1962 - Contêiner**, usa o módulo do posto de apoio dentro da caçamba de madeira. As três opções de cor também levam o módulo. A versão **Caçamba aberta** continua disponível como um item separado.

Os retrovisores usam as mesmas faces reflexivas com fundo e braço escuros. O acabamento interno cobre as frestas das colunas traseiras das portas. Na traseira, o engate de garfo com pino toma o lugar do engate de bola. A corrente e o reboque usam o mesmo ponto no pino, e o comando de engate continua em **T**.

Com Python 3.11+, gere a revisão a partir de uma cópia do pacote local **v4**. Use uma pasta de saída nova.

```powershell
python -B revise_fs25_v5.py pacote-local-v4 bandeirante_1962_fs25_local
python dt_check.py bandeirante_1962_fs25_local
```

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Validar o manifesto, as seis entradas e as duas malhas | O identificador principal aponta para a malha com contêiner e a caçamba aberta tem seu próprio item | Confirmado com o validador e a leitura do pacote |
| Conferir o engate, o retrovisor e as colunas na malha | Garfo com pino, superfície reflexiva preservada e vedação contínua | Confirmado nas prévias do Blender. O reflexo usa o renderizador do jogo |
| Usar a corrente traseira e testar `T` com um reboque compatível | Ambos alcançam o mesmo pino, com acoplamento e desacoplamento pelo comando | Coordenadas conferidas. Teste em jogo pendente |

## Revisão v6: Bandeirante único com posto de apoio

A revisão v6 deixa apenas um item no catálogo: o Bandeirante com o contêiner na caçamba. A oficina móvel separada, a caçamba aberta e as variantes de fábrica são removidas desse manifesto. O contêiner faz parte da malha do veículo.

Ao parar e sair do veículo, caminhe até a traseira. O atalho **F7** abre e percorre a seleção de pickup, trator de esteiras, escavadeira, carregadeira e caminhão articulado. O **F9** envia a chamada ao sistema de spawn do jogo junto ao jogador. Os atalhos podem ser remapeados na configuração `bandeirante_posto_teclas` do Mod Loader. O pedido não reproduz o menu nativo da estação avançada nem suas funções de reparo, combustível e transação: a API pública do Mod Loader permite solicitar um spawn, mas não abrir o menu da estação a partir do veículo. O engate traseiro continua disponível para rebocar a estação original quando se precisa desse menu e dessas funções.

O atalho traseiro depende do **Extended Luau** do Mod Loader, que precisa estar ligado na configuração global e exige reiniciar o jogo. A extensão habilita a API aos scripts Luau carregados pelo Mod Loader. Sem ela, o veículo nativo continua funcionando e os atalhos ficam inativos. O spawner F10 independente pode continuar desligado.

Para escolher cores livres da carroceria, do teto e do contêiner, execute `python pintar_bandeirante.py` com Python 3.11+ e escolha cada cor na janela. Ou use `--package` para indicar a pasta do mod, e `--body`, `--roof` e `--module` com valores RGB hexadecimais, por exemplo:

```powershell
python pintar_bandeirante.py --package "$env:APPDATA\Dirt Town\<perfil>\mods\bandeirante_1962_fs25_local" --body 185A8C --roof E2B523 --module 243447
```

Depois de salvar a pintura, recarregue os mods ou reapareça com o veículo para ver as cores. O seletor grava a configuração local do mod, não aplica a tinta pelo menu do jogo.

Com o pacote local v5 e o arquivo `bandeirante_1962_fs25_local.zip` original em `Downloads\Bandeirante-1962-Dirt-Town`, construa o pacote de catálogo único em uma pasta nova:

```powershell
Expand-Archive "$env:USERPROFILE\Downloads\Bandeirante-1962-Dirt-Town\bandeirante_1962_fs25_local-v5.zip" pacote-v5
python -B posto_apoio_v6.py pacote-v5\bandeirante_1962_fs25_local bandeirante_1962_fs25_local-v6
python dt_check.py bandeirante_1962_fs25_local-v6
```

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Converter uma cópia do pacote v5 para v6 e validar | Um item com contêiner, manifesto e arquivos de malha válidos | Confirmado com `dt_check.py` |
| Compilar o script traseiro e validar as teclas do Mod Loader | Sintaxe Luau válida e seleção configurável | Compilação Luau confirmada; integração em jogo pendente |
| Gravar três cores distintas numa cópia de teste | Carroceria, teto e contêiner guardam os valores escolhidos | Confirmado lendo de volta o TOML após a gravação |
| Recarregar, caminhar até a traseira e usar F7/F9 | Menu contextual aparece e solicita o veículo selecionado | Teste em jogo pendente; requer Extended Luau habilitado |
