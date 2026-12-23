# FrankTubeSearch

Busca de fichas de válvulas do [espelho brasileiro de Frank Philipse](https://tubedata.altanatubes.com.br/search/). A pesquisa e a paginação são executadas no navegador. O índice inclui fichas completas, dados resumidos, páginas do Vade Mecum e equivalências direcionais.

## Executar no notebook

Na raiz do repositório, inicie o servidor local com Python 3 e abra [a página de busca](http://127.0.0.1:8000/search/).

    python3 -m http.server 8000 --bind 127.0.0.1 --directory Web

Experimente `ECC83` e depois ` ECC83 ` com os dois espaços. O primeiro termo procura trechos do código. Os espaços delimitam o código exato. O caractere _ substitui uma posição e % corresponde a qualquer sequência. A busca exibe as correspondências diretas antes das equivalentes, até 200 fichas, dez por página.

A cópia inclui o índice pronto, os dados tabulares do Frank, o tema da busca e as imagens do cabeçalho. As páginas externas à busca, os PDFs, os GIFs de fichas e os torrents pertencem ao espelho completo. Os links relativos para esses arquivos dependem desse acervo.

## Estrutura e atualização

- [Web/search](Web/search) contém a interface, o JavaScript e o índice. Edite [links.json](Web/search/links.json) para mudar o torrent e o magnet nos dois idiomas.
- [Atualizador](Atualizador/LEIA-ME.md) importa as cinco tabelas de Web/vs_dbf. Para atualizar a cópia local, execute `python3 Atualizador/gerar.py` com Python 3.9 ou superior. Apenas database.json pode ser substituído.
- [Integracao/FrankSync.py](Integracao/FrankSync.py) é a cópia do script agendado no Windows. Os caminhos, o volume e o executável cwRsync são específicos do servidor. Não há conexão com SQL Server. A sincronização usa configuração e credenciais externas, ausentes do repositório.

Publique somente o conteúdo necessário de Web. Os arquivos web.config são específicos do IIS do espelho. A regra HTTPS da raiz aponta para o domínio de produção. Ao implantar em outro domínio, revise essa configuração. O servidor Python local ignora as regras do IIS.

## Testes

    python3 Atualizador/testes/atualizacao.py
    python3 Atualizador/testes/verificar.py /usr/lib/chromium/chromium
    python3 Integracao/teste_rsync.py

Os testes usam cópias temporárias. O teste de navegador usa a referência histórica de 52 consultas. O teste de integração requer Python 3.12 ou superior e rsync local no Linux. Ele simula falhas, testa a proteção dos diretórios e executa o atualizador em uma cópia do catálogo. Não realiza transferências para servidores externos.

## Origem

O catálogo e as imagens do cabeçalho são do acervo de Frank Philipse. A interface e as regras de pesquisa foram adaptadas da busca ASP.NET do espelho brasileiro. A inclusão desses materiais não atribui uma nova licença a eles.
