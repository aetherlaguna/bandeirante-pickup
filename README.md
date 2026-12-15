# Toyota Bandeirante Pack para Dirt Town

O pack inclui os esboços do jipe curto, da pickup e da oficina móvel. As três variantes compartilham as peças básicas em `blockout.py`. A oficina tem um marcador de posicionamento para o futuro spawner.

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
| Montar o pacote, instalar na pasta de mods e recarregar | O jogo aceita o manifesto e registra os três veículos na estação | Confirmado no log do Dirt Town 0.2.0, build Steam 27366926 |
| Colocar cada variante no mapa e testar direção, marcha à ré e freio | Os três veículos aparecem e respondem aos controles | Pendente |
| Acionar o spawner da oficina com espaço livre atrás | O veículo escolhido aparece uma vez em área livre | Pendente |
