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
```

O exportador gera `jipe_curto.glb`, `pickup.glb` e `oficina_movel.glb`. Cada GLB contém `shell` e uma roda esquerda reutilizável (`wheel`), com Y para cima e +Z para a frente. O marcador `spawn_point` da oficina fica no chão atrás da carroceria. O exportador usa os nomes de materiais do empacotador conforme a [documentação técnica do conversor da comunidade](https://github.com/veilednet/DirtTownModLoader/blob/main/tools/dt_glb.py).

## Integração com Dirt Town

O ZIP do Jeep Cherokee Overland em `references/` serve de referência para o manifesto nativo de formato 2, a associação do modelo, a suspensão e o rig. A referência usa quatro rodas vinculadas pelo rig. Os GLBs deste protótipo seguem a convenção de roda única documentada para o empacotador. A conversão para `.mesh` e a configuração dos veículos ainda precisam ser validadas em uma versão do jogo com suporte ao formato 2. O spawner ainda precisa de lógica de jogo.

| Verificação | Resultado esperado | Resultado observado |
| --- | --- | --- |
| Rodar a validação dos esboços e gerar a cena | Três variantes válidas e um arquivo `.blend` | Confirmado no Blender 4.5.16 LTS |
| Exportar os três GLBs e rodar o teste Python | Rodas centradas, carroceria com a frente em +Z e marcador exclusivo da oficina | Confirmado para as três variantes |
| Converter para `.mesh`, montar o pacote e recarregar na área de mods | As três variantes aparecem e podem ser dirigidas | Pendente |
| Acionar o spawner da oficina com espaço livre atrás | O veículo escolhido aparece uma vez em área livre | Pendente |
