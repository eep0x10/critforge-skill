---
name: critforge-skill
description: critforge-skill — criar miniaturas de RPG e boardgame com referências revisadas, geração 3D no Meshy e entrega de STL corrigido, dimensionado e validado. Use para personagens e monstros; não inclui fatiamento.
---

# critforge-skill · Miniaturas: imagem → Meshy → STL revisado

Identificador da skill e do repositório — `critforge-skill`.

## Padrões

- Modelo textual preferido pelo mantenedor: `gpt-6.1-sol`, esforço proporcional (medium como ponto inicial). Respeitar os modelos e controles realmente disponíveis no host. Nunca afirmar que este arquivo alterou o modelo ativo; não criar agentes só para trocar modelo. Scripts cuidam de operações determinísticas.
- Trava de edição visual: quando uma vista aprovada existir, uma mudança de pose deve usar edição daquela vista como primeira referência. Não gerar uma vista estrutural nova apenas a partir de outra orientação. Referências secundárias servem para confirmar detalhes, nunca para substituir a vista aprovada.
- Pasta padrão de entrega: `~/Downloads/CritForge/<projeto>`. Essa pasta de entrega deve conter somente o STL final; imagens, STL original, relatórios e evidências ficam na pasta privada de trabalho fora de Downloads. Nunca usar o repositório público como destino de modelos privados.

- Personagem sem base ou terreno integrado, dimensionado para uma base separada de 32 mm.
- Monstros usam múltiplos de células de 32 mm, como 2×2 ou 4×2.
- Personagem humanoide comum: alvo de 38 mm de altura e máximo de 45 mm. Para monstros ou escala explicitamente diferente, registrar limites próprios com `workflow.py limits`.
- Entrega final: STL corrigido e evidências. Orientação, Hollow, Drill, suportes, layout e fatiamento pertencem ao usuário.
- Nunca iniciar uma impressão física.

Antes de alterar código ou operar projetos, ler [AGENTS.md](AGENTS.md). Para outro PC, seguir [continuidade](docs/HANDOFF.md).

## Fluxo

1. **Retomar com estado:** executar `scripts/workflow.py status PROJETO`. Projetos privados ficam fora da skill e do repositório.
2. **Pesquisar referências antes de criar:** para qualquer personagem, monstro, unidade ou kit nomeado, buscar primeiro referências online atuais e confiáveis (priorizar fabricante/licenciante e depois lojas ou catálogos com fotos reais). Registrar URLs e o que cada fonte confirma em `01-referencias-online/fontes.md`. Baixar apenas imagens necessárias para a referência privada e inspecioná-las. Nunca substituir uma identidade específica por um monstro genérico.
3. **Criar referências com travas de identidade:** ler [referência visual](references/images.md). Usar as referências online como âncora e gerar frente, verso traseiro em diagonal de aproximadamente 25–35 graus e detalhe do rosto/cabeça consistentes, sem base. Toda miniatura deve ter uma pose de ação contextual, distinta e não genérica; braços, pernas e torso devem contar uma ação clara sem ultrapassar o footprint da base. Ao alterar a pose, preservar por edição controlada a identidade já aprovada: o verso aprovado é referência obrigatória para qualquer novo verso, nunca se recria o verso usando apenas a frente. Estandarte, costelas, placas, cauda, armas, ganchos e número de membros são invariantes; qualquer elemento novo, removido ou trocado reprova a imagem. A diagonal traseira deve revelar profundidade sem virar rotação reta. Revisar silhueta, anatomia, pose, mãos, arma, estandarte, acessórios, espessuras, escala e enquadramento. Corrigir falhas antes de apresentar.
4. **Aprovar imagens:** usar enquete/popup clicável quando disponível. Registrar os arquivos aprovados com `workflow.py approve-images`; a aprovação fica vinculada aos hashes.
5. **Gerar no Meshy:** ler [API e comandos](references/commands.md). O padrão é `meshy.py submit PROJETO --mode image-4k`: Meshy 7.1, geometria 4K, aprimoramento de imagem alinhado ao preset web e vista frontal como entrada; verso/rosto são referências de QA. A API Multi-Image aceita no máximo geometria 2K; use `--mode multi-image-2k` apenas quando consistência entre vistas for mais importante que 4K. A chave vem somente de `MESHY_API_KEY`.
6. **Revisar antes de aceitar:** baixar e renderizar o STL real. Comparar frente, costas, laterais, rosto, mãos, arma, capa, estandarte e acessórios com todas as referências online e aprovadas. Procurar peças fundidas, acessórios inventados, colisões, duplicações, membros errados, elementos traseiros inventados ou ausentes, detalhes frágeis e mudança indevida da identidade. Um STL fechado pode continuar artisticamente errado.
7. **Regenerar quando bugado:** se houver erro artístico ou estrutural relevante, rejeitar a tentativa. Corrigir a referência que causou ambiguidade quando necessário e criar um projeto de revisão separado. No máximo duas novas gerações por conjunto aprovado sem voltar ao usuário; nunca repetir um POST incerto.
8. **Corrigir e dimensionar:** preservar o original. Aplicar a menor correção que resolva o defeito, remover base/terreno quando solicitado e comparar antes/depois. Confirmar Z vertical e aplicar escala UNIFORME para a altura e o footprint; nunca deformar apenas o eixo Z. O alvo de 38 mm pode diminuir para caber na base, informando a altura resultante; `mesh.py scale` assenta o modelo em Z=0. Inspecionar o final com `--units mm --intersections --base-mm 32`.
9. **Aceitar o STL final:** só registrar `final-stl` quando a escala estiver confirmada, a silhueta couber na base planejada e as revisões visual e de malha tiverem evidência atual. Para monstros, registrar limites próprios com `workflow.py limits`; `workflow.py report` deve retornar `delivery_ready=true`.

## Lições de geometria

- Caudas devem continuar a coluna a partir do centro posterior da pelve, com raiz sólida e visível nas vistas reais, sem ligação acidental à coxa ou capa. Conferir o formato na referência; não substituir uma cauda cônica por segmentos arredondados.
- Uma única componente fechada não comprova união anatomicamente correta. Inspecionar a raiz por trás e pelos dois lados; reparar somente a área confirmada. Não reutilizar coordenadas ou pontes de outro modelo.
- Nunca registrar visual como aprovada sem abrir os renders do STL final. Sem vista disponível ou bloqueio de ferramenta, registrar a limitação e pedir exceção explícita para prosseguir com menos referências; não contornar filtros.

## Critérios de rejeição

Regerar ou reparar antes da entrega quando qualquer item for relevante:

- rosto ou identidade divergente das referências;
- arma, roupa, cauda, asa ou ornamento fundido ao corpo de forma não intencional;
- membro extra, mão deformada, peça duplicada ou acessório inventado;
- componente solto sem função, malha aberta, normais incoerentes ou auto-interseções importantes;
- base integrada quando o pedido exige base separada;
- escala sem unidade confirmada, altura final acima do limite ou encaixe incompatível com a base.

Detalhes e ferramentas: [revisão de malha](references/mesh.md). Use `preview.py` para vistas reais; imagens geradas por IA não comprovam o STL.

## Segurança e publicação

Não gravar chave, URL assinada, resposta bruta, imagem do personagem ou modelo 3D no repositório público. Uma submissão incerta bloqueia novo POST até recuperar a tarefa existente. Publicar somente arquivos do manifesto após `scripts/public_audit.py` e revisão da identidade dos commits.
