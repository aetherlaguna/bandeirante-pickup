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
