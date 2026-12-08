# Contribuir com o Bússola Sistema PDV Open Source

O guia completo de contribuição (código, testes, relatos de defeito, regras do projeto e
apoio financeiro via PIX) está em português em **[`CONTRIBUINDO.md`](CONTRIBUINDO.md)**.

## Resumo rápido para quem envia código

- **Python 3.12+** com instalação editável: `python -m pip install -e ".[dev]"`
- **Verificações obrigatórias antes de abrir Pull Request:**
  ```bash
  make lint    # ruff check src tests
  make tipos   # mypy src
  make test    # pytest (QT_QPA_PLATFORM=offscreen)
  ```
- **Regras invioláveis:** dinheiro em centavos inteiros (`Dinheiro`, nunca `float`),
  regras de negócio no domínio/serviços (a tela não calcula), toda escrita auditada e
  sem dados pessoais reais em testes, capturas ou *issues*.
- **Escopo:** controle interno offline, sem emissão fiscal ([`ADR-029`](docs/DECISOES.md)).
- **Licença:** [`GPL-2.0-or-later`](LICENSE) (veja [`NOTICE.md`](NOTICE.md)).
- **Segurança:** relatos privados conforme [`SECURITY.md`](SECURITY.md).
