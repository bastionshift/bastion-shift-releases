#!/usr/bin/env python3
"""Confere uma publicação contra a assinatura do dono. Só leitura, sem segredo; usa Python 3.9+ e o openssl do sistema.

  conferir_publicado.py pasta <pasta> --tag vX [--chaves chaves.json]     rascunho baixado, antes de publicar
  conferir_publicado.py publico [--estado arq.json] [--rapido] [--tag vX] o que está no ar (CI e vigia fora do GitHub)

Saída: 0 = tudo confere; 1 = NÃO confere (alertar); 2 = não deu para conferir (rede, uso). Nunca trata 2 como sucesso.
--estado guarda a maior tag já vista: um arquivo de versão antigo, embora assinado, vira alerta (volta de versão).
--rapido não baixa o jogo e o launcher; confere só as assinaturas e a coerência entre os arquivos.
"""
import argparse, base64, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

CHAVES = {"prod-2026-a": "-----BEGIN PUBLIC KEY-----\nMFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEivZKwjlsfWpcWwxHj9UbEyYOaX4g\n/RSeLWrsmUgJOvD8ZoYJEgaqVxkHj+OwUh4aIqCPuu3WvoO5y10ZLT2dmg==\n-----END PUBLIC KEY-----\n"}
SITE = "https://bastionshift.com"
RELEASES = "https://github.com/bastionshift/bastion-shift-releases/releases/download/"
PAPEIS = ["feed", "jogo", "launcher", "site"]
TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)-online\.(\d+)")


class Reprovado(Exception): pass
class SemResposta(Exception): pass


def exige(ok, msg):
    if not ok:
        raise Reprovado(msg)


def ordem(tag):
    m = TAG.fullmatch(tag) if isinstance(tag, str) else None
    exige(m, "tag fora do formato do canal online")
    return tuple(int(x) for x in m.groups())


def assinatura_ok(dados, sig, chaves):
    if not isinstance(sig, dict) or sig.get("alg") != "ES256" or sig.get("kid") not in chaves:
        return False
    valor = str(sig.get("value", ""))
    try:
        der = base64.urlsafe_b64decode(valor + "=" * (-len(valor) % 4))
    except ValueError:
        return False
    with tempfile.TemporaryDirectory() as d:
        nomes = [os.path.join(d, n) for n in ("chave.pem", "sig.der", "dados")]
        for nome, corpo in zip(nomes, (chaves[sig["kid"]].encode(), der, dados)):
            with open(nome, "wb") as f:
                f.write(corpo)
        r = subprocess.run(["openssl", "dgst", "-sha256", "-verify", nomes[0], "-signature", nomes[1], nomes[2]], capture_output=True)
        return r.returncode == 0


def canonico_feed(f):
    linhas = ["bastion-feed-v2", f["channel"], f["tag"], f["installer"], f["sha256"], f["installerUrl"], str(f["size"]), f["launcherMin"], str(len(f["files"]))]
    linhas += ["%s\t%s\t%s" % (a["path"], a["size"], a["sha256"]) for a in f["files"]]
    return ("\n".join(linhas) + "\n").encode()


def canonico_liberacao(l):
    linhas = ["bastion-liberacao-v1", l["tag"], l["commit"], l["execucao"], l["launcherTag"], str(len(l["arquivos"]))]
    linhas += ["%s\t%s\t%s\t%s" % (a["papel"], a["nome"], a["tamanho"], a["sha256"]) for a in l["arquivos"]]
    return ("\n".join(linhas) + "\n").encode()


def confere_par(feed_bytes, lib_bytes, chaves):
    """Assinaturas dos dois arquivos e coerência entre eles. Devolve (feed, liberacao, arquivos por papel)."""
    try:
        feed, lib = json.loads(feed_bytes), json.loads(lib_bytes)
        exige(assinatura_ok(canonico_feed(feed), feed.get("sig"), chaves), "assinatura do arquivo de versao nao confere")
        exige(lib.get("formato") == "bastion-liberacao-v1", "formato da liberacao")
        exige(assinatura_ok(canonico_liberacao(lib), lib.get("sig"), chaves), "assinatura da liberacao nao confere")
        exige([a["papel"] for a in lib["arquivos"]] == PAPEIS, "liberacao sem um arquivo de cada papel")
        exige(re.fullmatch(r"launcher-v\d+\.\d+\.\d+", lib["launcherTag"]), "launcherTag invalida")
        exige(all(re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", a["nome"]) for a in lib["arquivos"]), "nome de arquivo invalido")
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise Reprovado("arquivo malformado (%s)" % type(e).__name__)
    ordem(feed["tag"])
    arq = {a["papel"]: a for a in lib["arquivos"]}
    exige(feed["channel"] == "online" and feed["tag"] == lib["tag"], "feed e liberacao sao de versoes diferentes")
    exige(arq["feed"]["sha256"] == hashlib.sha256(feed_bytes).hexdigest(), "o feed nao e o da liberacao")
    exige((feed["installer"], feed["size"], feed["sha256"]) == (arq["jogo"]["nome"], arq["jogo"]["tamanho"], arq["jogo"]["sha256"]), "o jogo do feed nao e o da liberacao")
    exige(feed["installerUrl"] == RELEASES + feed["tag"] + "/" + feed["installer"], "endereco do jogo fora do repositorio de releases")
    return feed, lib, arq


def abrir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "conferencia/1", "Cache-Control": "no-cache"})
    for i in range(4):
        try:
            return urllib.request.urlopen(req, timeout=60)
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == 3:
                raise SemResposta("%s respondeu %d" % (url, e.code))
        except OSError as e:
            if i == 3:
                raise SemResposta("%s: %s" % (url, type(e).__name__))
        time.sleep(2 ** i)


def baixar(url, limite=4 << 20):
    try:
        with abrir(url) as r:
            corpo = r.read(limite + 1)
    except OSError as e:
        raise SemResposta("%s: %s" % (url, type(e).__name__))
    exige(len(corpo) <= limite, "resposta grande demais: " + url)
    return corpo


def confere_fluxo(f, a, rotulo):
    h, n = hashlib.sha256(), 0
    while bloco := f.read(1 << 20):
        h.update(bloco); n += len(bloco)
        exige(n <= a["tamanho"], rotulo + ": maior que o assinado")
    exige(n == a["tamanho"] and h.hexdigest() == a["sha256"], rotulo + ": difere do assinado")
    print("OK", rotulo)


def confere_url(url, a, rotulo):
    try:
        with abrir(url) as r:
            confere_fluxo(r, a, rotulo)
    except OSError as e:
        raise SemResposta("%s: %s" % (url, type(e).__name__))


def cmd_pasta(o, chaves):
    ler = lambda n: open(os.path.join(o.pasta, n), "rb").read()
    feed, lib, arq = confere_par(ler("online-release.json"), ler("liberacao.json"), chaves)
    exige(feed["tag"] == o.tag, "a liberacao e de outra versao")
    for papel in ("jogo", "launcher", "site"):
        with open(os.path.join(o.pasta, arq[papel]["nome"]), "rb") as f:
            confere_fluxo(f, arq[papel], papel)
    atual = json.loads(baixar(SITE + "/data/online-release.json")) if not o.sem_rede else None
    if atual:
        exige(ordem(o.tag) >= ordem(atual.get("tag")), "a versao no ar e mais nova; volta de versao recusada")
    print("CONFERE", o.tag, lib["commit"])


def cmd_publico(o, chaves):
    feed_bytes = baixar(SITE + "/data/online-release.json")
    try:
        tag = json.loads(feed_bytes)["tag"]
    except (ValueError, KeyError, TypeError):
        raise Reprovado("feed no ar malformado")
    ordem(tag)
    feed, lib, arq = confere_par(feed_bytes, baixar(RELEASES + tag + "/liberacao.json"), chaves)
    exige(not o.tag or tag == o.tag, "no ar esta %s, esperado %s" % (tag, o.tag))
    visto = None
    if o.estado and os.path.exists(o.estado):
        with open(o.estado, encoding="utf-8") as f:
            visto = json.load(f)
        exige(ordem(tag) >= ordem(visto["tag"]), "volta de versao: ja esteve no ar %s, agora %s" % (visto["tag"], tag))
        exige(tag != visto["tag"] or lib["commit"] == visto["commit"], "mesma tag com outro commit")
    if not o.rapido:
        confere_url(feed["installerUrl"], arq["jogo"], "jogo")
        # Os dois caminhos do launcher: o que o site entrega e o que a release guarda.
        confere_url(SITE + "/download/launcher", arq["launcher"], "launcher pelo site")
        confere_url(RELEASES + lib["launcherTag"] + "/" + arq["launcher"]["nome"], arq["launcher"], "launcher pela release")
    if o.estado:
        with open(o.estado + ".novo", "w", encoding="utf-8") as f:
            json.dump({"tag": tag, "commit": lib["commit"]}, f)
        os.replace(o.estado + ".novo", o.estado)
    print("CONFERE", tag, lib["commit"], "(so assinaturas)" if o.rapido else "")


def main():
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("pasta"); a.add_argument("pasta"); a.add_argument("--tag", required=True); a.add_argument("--sem-rede", action="store_true")
    a.add_argument("--chaves", help="so para testes: JSON kid -> PEM no lugar da chave do dono")
    b = s.add_parser("publico"); b.add_argument("--estado"); b.add_argument("--rapido", action="store_true"); b.add_argument("--tag")
    o = p.parse_args()
    chaves = CHAVES
    if getattr(o, "chaves", None):
        with open(o.chaves, encoding="utf-8") as f:
            chaves = json.load(f)
    try:
        {"pasta": cmd_pasta, "publico": cmd_publico}[o.cmd](o, chaves)
    except Reprovado as e:
        print("NAO CONFERE:", e); return 1
    except (SemResposta, OSError, ValueError, KeyError) as e:
        print("NAO DEU PARA CONFERIR:", e); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
