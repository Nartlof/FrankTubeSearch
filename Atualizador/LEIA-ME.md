# Busca de válvulas do Frank

A busca estática está em https://tubedata.altanatubes.com.br/search/. A versão ASP.NET foi arquivada fora da raiz Web em Frank/Arquivo-ASP.NET. O IIS utiliza somente o pool estático Frank neste site.

## Atualização automática no LattePanda4

O Agendador do Windows executa a tarefa RSynk. O programa C:\ProgramData\LP4-RSynk\FrankSync.py faz a prévia, a sincronização e a validação dos cinco arquivos de dados. Se uma dessas etapas falhar, a tarefa termina com erro sem chamar o atualizador. O rsync protege /search/ e o antigo endereço /search-js/ contra transferências e exclusões. A pasta Atualizador fica fora da raiz sincronizada.

Depois da validação, a tarefa executa D:\Shared\Internet\Frank\Atualizador\gerar.py mesmo quando o rsync não trouxe novos arquivos. Se a geração do índice falhar, a tarefa informa erro. O banco TubeData foi mantido para consultas históricas. A rotina não lê nem atualiza o SQL Server.

Consulte C:\ProgramData\LP4-RSynk\RSynk.log em UTF-8. Uma execução completa registra preview, transfer, parsed rows, database.json OK e OK. Para antecipar uma sincronização, execute a tarefa RSynk pelo Agendador. Uma chamada isolada ao rsync fora dessa tarefa não dispara o gerador.

A tarefa usa uma conta administrativa. Como gerar.py está no compartilhamento, o programa verifica o SHA-256 do código antes de executá-lo. Se o próprio gerar.py for modificado, revise a nova versão e atualize UPDATER_SHA256 em FrankSync.py com o valor calculado por Get-FileHash -Algorithm SHA256. Edições nos dados, nos links, no HTML ou no JavaScript não exigem esse passo.

## Regerar apenas o índice manualmente

Execute o programa após uma sincronização bem-sucedida com os cinco arquivos do Frank completos. Requer Python 3.9 ou mais recente e usa apenas a biblioteca padrão. Pode ser executado de qualquer diretório.

No notebook, com o compartilhamento montado

    python3 /mnt/Shared/Internet/Frank/Atualizador/gerar.py

No Windows, caso o Python esteja instalado

    py -3 D:\Shared\Internet\Frank\Atualizador\gerar.py

O script lê Web/vs_dbf e atualiza somente Web/search/database.json. Se nada mudou, o arquivo conserva a data de modificação. A gravação usa um arquivo temporário na mesma pasta e substitui o índice de uma só vez. Uma falha de leitura ou validação mantém o índice anterior. Não execute duas atualizações ao mesmo tempo.

## Manutenção

Edite os arquivos diretamente em Web/search.

- index.html contém a página e os estilos.
- search.js contém a pesquisa, paginação, alternância de idioma e preenchimento dos links pelo DOM.
- links.json contém torrent e magnet uma única vez para os dois idiomas. Use UTF-8 e & literal.
- web.config define a política de segurança da busca.
- database.json contém fabricantes, códigos, equivalências e fichas. O navegador revalida esse arquivo ao carregar a página. A busca exige HTTP ou HTTPS.

O índice atual também serve de histórico para a importação seguinte. Preserve-o em seus backups. Se estiver ausente, o programa inicia com Atualizador/base-inicial.json.gz, cópia imutável das três tabelas públicas do TubeData, e incorpora os cinco arquivos atuais. Essa recuperação não inclui registros adicionados e depois retirados das fontes desde a criação da base inicial. Em caso de corrupção, restaure uma cópia válida antes de executar o programa.

Os arquivos sources, sheets, equivalent, vademecum e short usam extensão .dbf e texto Windows-1252. O programa mantém as fichas e equivalências antigas como o importador original. Os códigos têm até 15 caracteres. As fichas resumidas preservam o sistema histórico ou usam o primeiro sistema preenchido do código.

## Verificação

A partir desta pasta, execute

    python3 testes/atualizacao.py
    python3 testes/verificar.py /usr/lib/chromium/chromium

O primeiro teste trabalha numa cópia temporária. O segundo usa um servidor HTTP local e compara 52 pesquisas com 3.491 linhas do SQL da época da migração, incluindo a ordem. Também verifica a paginação, os idiomas e os dois links. Atualizações posteriores do acervo podem justificar diferenças.

Os 26 nomes de GIF que contêm barra no cadastro usam hífen no caminho físico. A ficha histórica /sheets/084/3/394A_WE.pdf não estava disponível no espelho na data da migração.
