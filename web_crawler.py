#!/usr/bin/env python3
"""
Web Crawler simples em Python.

Diferença para um scraper:
  - Scraper: visita URLs conhecidas e EXTRAI dados delas.
  - Crawler: parte de uma URL inicial, DESCOBRE novos links em cada página
    e continua visitando (fila + conjunto de "já visitados"), até um limite.

Este crawler:
  - Faz busca em largura (BFS) a partir de uma URL inicial
  - Fica no mesmo domínio (por padrão)
  - Respeita o robots.txt
  - Tem limite de páginas, de profundidade e pausa entre requisições
  - Salva título, status, profundidade e nº de links de cada página em JSON/CSV

Uso:
  pip install requests beautifulsoup4
  python web_crawler.py https://exemplo.com --max-paginas 50 --profundidade 2
"""

import argparse
import csv
import json
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "MeuCrawler/1.0 (+uso educacional)"


class WebCrawler:
    def __init__(self, url_inicial, max_paginas=50, profundidade_max=2,
                 pausa=1.0, mesmo_dominio=True, timeout=10):
        self.url_inicial = self.normalizar(url_inicial)
        self.dominio = urlparse(self.url_inicial).netloc
        self.max_paginas = max_paginas
        self.profundidade_max = profundidade_max
        self.pausa = pausa
        self.mesmo_dominio = mesmo_dominio
        self.timeout = timeout

        self.sessao = requests.Session()
        self.sessao.headers["User-Agent"] = USER_AGENT

        self.fila = deque([(self.url_inicial, 0)])  # (url, profundidade)
        self.visitados = set()
        self.enfileirados = {self.url_inicial}
        self.resultados = []
        self.robots = self.carregar_robots()

    # ---------- utilitários ----------
    @staticmethod
    def normalizar(url):
        """Remove #fragmento e barra final para evitar duplicatas."""
        url, _ = urldefrag(url)
        return url.rstrip("/") if urlparse(url).path not in ("", "/") else url

    def carregar_robots(self):
        rp = RobotFileParser()
        partes = urlparse(self.url_inicial)
        robots_url = f"{partes.scheme}://{partes.netloc}/robots.txt"
        try:
            resp = self.sessao.get(robots_url, timeout=self.timeout)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                rp.parse([])  # sem robots.txt = tudo permitido
        except requests.RequestException:
            rp.parse([])
        return rp

    def url_valida(self, url):
        partes = urlparse(url)
        if partes.scheme not in ("http", "https"):
            return False
        if self.mesmo_dominio and partes.netloc != self.dominio:
            return False
        # ignora arquivos que não são páginas
        extensoes = (".jpg", ".jpeg", ".png", ".gif", ".pdf", ".zip",
                     ".mp4", ".mp3", ".css", ".js", ".svg", ".ico")
        if partes.path.lower().endswith(extensoes):
            return False
        return self.robots.can_fetch(USER_AGENT, url)

    def extrair_links(self, html, url_base):
        soup = BeautifulSoup(html, "html.parser")
        links = set()
        for a in soup.find_all("a", href=True):
            absoluto = self.normalizar(urljoin(url_base, a["href"].strip()))
            if self.url_valida(absoluto):
                links.add(absoluto)
        titulo = soup.title.get_text(strip=True) if soup.title else ""
        return titulo, links

    # ---------- loop principal ----------
    def rodar(self):
        while self.fila and len(self.visitados) < self.max_paginas:
            url, profundidade = self.fila.popleft()
            if url in self.visitados:
                continue
            self.visitados.add(url)

            try:
                resp = self.sessao.get(url, timeout=self.timeout)
            except requests.RequestException as erro:
                print(f"[ERRO] {url}: {erro}")
                self.resultados.append({"url": url, "status": None,
                                        "profundidade": profundidade,
                                        "titulo": "", "links": 0,
                                        "erro": str(erro)})
                continue

            tipo = resp.headers.get("Content-Type", "")
            titulo, links = "", set()
            if resp.ok and "text/html" in tipo:
                titulo, links = self.extrair_links(resp.text, resp.url)

            print(f"[{len(self.visitados)}/{self.max_paginas}] "
                  f"{resp.status_code} prof={profundidade} {url} ({len(links)} links)")

            self.resultados.append({"url": url, "status": resp.status_code,
                                    "profundidade": profundidade,
                                    "titulo": titulo, "links": len(links),
                                    "erro": ""})

            # descobre novos links (é isso que torna isto um crawler)
            if profundidade < self.profundidade_max:
                for link in links:
                    if link not in self.enfileirados:
                        self.enfileirados.add(link)
                        self.fila.append((link, profundidade + 1))

            time.sleep(self.pausa)  # educação com o servidor

        return self.resultados

    # ---------- saída ----------
    def salvar_json(self, caminho):
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(self.resultados, f, ensure_ascii=False, indent=2)

    def salvar_csv(self, caminho):
        campos = ["url", "status", "profundidade", "titulo", "links", "erro"]
        with open(caminho, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(self.resultados)


def main():
    p = argparse.ArgumentParser(description="Web crawler simples")
    p.add_argument("url", help="URL inicial")
    p.add_argument("--max-paginas", type=int, default=50)
    p.add_argument("--profundidade", type=int, default=2)
    p.add_argument("--pausa", type=float, default=1.0,
                   help="segundos entre requisições")
    p.add_argument("--outros-dominios", action="store_true",
                   help="permite sair do domínio inicial")
    p.add_argument("--saida", default="resultado",
                   help="nome base dos arquivos de saída (.json e .csv)")
    args = p.parse_args()

    crawler = WebCrawler(args.url, args.max_paginas, args.profundidade,
                         args.pausa, mesmo_dominio=not args.outros_dominios)
    crawler.rodar()
    crawler.salvar_json(f"{args.saida}.json")
    crawler.salvar_csv(f"{args.saida}.csv")
    print(f"\nPronto: {len(crawler.resultados)} páginas -> "
          f"{args.saida}.json / {args.saida}.csv")


if __name__ == "__main__":
    main()
