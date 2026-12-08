# Política de segurança

> **Projeto:** Bússola Sistema PDV Open Source

## Versões suportadas

| Versão | Fase | Suporte a correções de segurança |
|---|---|---|
| `0.16.x` | **Beta** | ✅ Ativo (branch `main`) |
| `0.15.x` | Pré-alfa (encerrada) | ⚠️ Atualize para `0.16.x` |
| `< 0.15.0` | Histórica | ❌ Sem suporte |

## Como relatar uma vulnerabilidade

**Não** publique vulnerabilidades, credenciais, arquivos `pdv.db` reais, tokens ou dados
pessoais em *issues* públicas.

Use um dos canais privados abaixo:

1. **GitHub Security Advisories (preferencial):** aba **Security → Advisories → Report a vulnerability** em `https://github.com/davidcreator/bussolapdv/security`.
2. **E-mail do mantenedor:** `contato@davidalmeida.xyz` (assunto sugerido: `[SEGURANÇA] Bússola PDV — resumo curto`).

### O que incluir no relato
- Versão instalada (`bussola --version`) e sistema operacional (Windows/Linux/macOS);
- Descrição clara do impacto e passos mínimos para reproduzir (com **dados fictícios**);
- Sugestão de mitigação, se houver.

O projeto é mantido de forma aberta e voluntária, sem SLA contratual; relatos confirmados
recebem correção priorizada antes da divulgação pública.

## Modelo de ameaça e limitações conhecidas

- **SQLite local:** o banco `pdv.db` fica no computador da loja. A trilha de auditoria
  (*append-only* com cadeia SHA-256) **detecta** adulteração casual, mas não impede que um
  administrador com acesso direto ao sistema operacional substitua o arquivo inteiro.
  Mitigue com permissões do sistema operacional e cópias externas verificadas
  ([`docs/BACKUP.md`](docs/BACKUP.md)).
- **Senhas:** armazenadas exclusivamente como hash **Argon2id**, com bloqueio temporário
  por tentativas falhas. A recuperação de senha do *Admin Master* (`bussola recuperar-master`)
  exige **acesso local ao banco** e **não** é exposta pela API HTTP/rede.
- **Backups:** as cópias locais possuem manifesto e hash SHA-256, porém **não são
  criptografadas** automaticamente. Proteja pendrives e contas de nuvem (S3/Azure).
- **Assinatura digital:** enquanto os instaladores não possuírem certificado Authenticode
  / Apple Developer, confira sempre o hash em `SHA256SUMS.txt` na página de *Releases*.
- **Dados pessoais (LGPD):** quem opera o sistema na loja/ONG é o controlador dos dados
  cadastrados (clientes, vendas, backups) e responsável pela política de retenção e acesso.
