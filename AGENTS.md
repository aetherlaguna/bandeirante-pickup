# Repository Guidelines

## Projeto e variantes

O Toyota Bandeirante Pack para Dirt Town inclui três variantes: jipe curto, pickup e oficina móvel com spawner de veículos. Consulte o mod Jeep Cherokee Overland como referência técnica de estrutura e integração com o jogo.

## Modelagem e arquitetura

Mantenha os arquivos do mod em `baiderante-pickup/`. Modele os veículos no Blender e use Python para automatizar etapas repetitivas, como validação e exportação. Compartilhe componentes entre as variantes e mantenha ferramentas reutilizáveis separadas dos arquivos específicos de cada veículo. Use nomes descritivos para arquivos, objetos do Blender e scripts.

## Documentação e testes

Atualize a documentação durante o desenvolvimento. Registre no README os pré-requisitos e os comandos de execução, exportação e teste à medida que forem definidos. Automatize os testes sempre que possível. Valide os componentes compartilhados, a exportação de cada variante e o funcionamento do spawner. Para verificações manuais, registre os passos, o resultado esperado e o resultado observado.

## Segurança e autonomia

Preserve os arquivos originais do jogo. Desenvolva e teste em uma cópia de trabalho ou na pasta de mods. Prossiga com a implementação dentro do escopo aprovado sem solicitar confirmação a cada alteração.

## Commits e pull requests

Use Conventional Commits, com mensagens como `feat(spawner): adiciona seleção de veículos` e `docs: atualiza instruções de exportação`. Altere exatamente um arquivo por commit. Confira a área de stage com `git diff --cached --name-only` antes de efetivar o commit.

Execute `git push` após cada commit, antes de criar o próximo. Confirme que o envio foi concluído. Em pull requests, descreva as alterações, vincule issues relevantes e liste os testes executados. Inclua capturas de tela para mudanças visuais.
