# Signal Engine

Automação para auditoria web, mensuração e análise de dados. Ferramentas de linha de comando para investigação técnica e geração de relatórios.

## Instalação

Python 3.10 ou superior.

```bash
python -m venv .venv
```

Ative o ambiente virtual e instale as dependências:

```bash
python -m pip install -r requirements.txt
```

Para inspeção com navegador:

```bash
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
```

## Uso

### Auditoria web

```bash
python -m signal_engine web https://example.com --output audit.html
```

Inspeciona HTML, título, meta description, headings, viewport, canonical, imagens, links sem parâmetros, cabeçalhos HTTP e indícios de tags. Aponta recomendações sem atribuir notas arbitrárias. Não mede Core Web Vitals, não testa links individualmente e não substitui uma auditoria de acessibilidade ou segurança.

### Mensuração

```bash
python -m signal_engine web https://example.com --browser --expected examples/expected-events.json --output tracking.json
```

Captura nomes de eventos GA4 e IDs de mensuração em requisições observadas no navegador. Compara contagens com um plano JSON e lista eventos do dataLayer e nomes de chaves, sem armazenar valores de parâmetros. A detecção no HTML é apenas um indício de instalação. A captura não confirma ingestão no GA4, não cobre todos os endpoints server-side ou eventos do Measurement Protocol, nem prova duplicidade em situações em que vários disparos sejam esperados.

A sessão é nova, limitada ao carregamento inicial. Não concede consentimento, clica ou envia formulários. Revise o plano de eventos para cada site.

### Auditoria GTM

```bash
python -m signal_engine gtm examples/container.json
```

Analisa um arquivo exportado do GTM: contagem de componentes, nomes repetidos, tags sem acionador e referências não resolvidas. Os resultados são pontos de investigação, não uma validação completa do container. Não altera nem publica tags.

### Variações de indicadores

```bash
python -m signal_engine anomalies examples/conversions.csv --window 7 --threshold 0.4 --output anomalies.html
```

Compara cada observação com a mediana das anteriores. A janela é definida em observações, não necessariamente dias. Indica variações para investigação; não comprova falha de mensuração.

## Estrutura

- `signal_engine/web.py`: inspeção estática.
- `signal_engine/tracking.py`: detecção de tags, dataLayer e GA4.
- `signal_engine/gtm.py`: auditoria de containers.
- `signal_engine/analytics.py`: análise de indicadores.
- `signal_engine/report.py`: saída HTML e JSON.

## Testes

```bash
python -m unittest discover -s tests -v
```

## Cuidados

Execute somente em sites autorizados. O navegador faz requisições reais e pode gerar eventos de visita. Não execute em páginas que exponham dados sensíveis. URLs, títulos, nomes de eventos e chaves podem aparecer nos relatórios; revise antes de compartilhar. Não versione exportações reais de containers, credenciais, dados de clientes ou relatórios. Os arquivos em `examples/` são fictícios.

## Próximos passos

Verificação de links internos, integração PageSpeed, cenários controlados de interação, reconciliação de dados e modelos de tagueamento revisáveis.
