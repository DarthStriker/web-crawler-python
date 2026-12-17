# web-crawler-python

Web crawler simples em Python, feito para estudo de segurança da informação e pentest (fase de reconhecimento).

Ele parte de uma URL, segue os links do mesmo domínio em ordem de profundidade, respeita o `robots.txt` e salva URL, status, profundidade, título e número de links de cada página em JSON e CSV.

> Use só em alvos autorizados: seus próprios ambientes, laboratórios do curso ou programas de bug bounty dentro do escopo.

## Como usar

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python web_crawler.py https://site.com --max-paginas 20 --profundidade 2
```

Opções: `--max-paginas`, `--profundidade`, `--pausa` (segundos entre requisições), `--outros-dominios` e `--saida` (nome base dos arquivos de resultado).
