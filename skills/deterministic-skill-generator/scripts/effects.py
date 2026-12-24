import re

from runtime import local_file

EFFECT = re.compile(
    r"pay(s|ing|ments?)?|paid|charg(e|es|ing)|purchas(e|es|ing)|refunds?|pag(a|ar|os?|ue|amos)|cobr(a|ar|os?)|compr(a|ar)"
    r"|publish(es|ing|ed)?|deploy(s|ing|ed|ments?)?|publi(ca|car|can|que|cado)|despl(egar|iega)"
    r"|sends?|sending|sent|envi(ar|e|en)|env[ií]an?|env[ií]os?|mand(a|ar)"
    r"|delet(e|es|ing|ed)|eras(e|es|ing)|purg(e|es|ing)|borr(a|ar|an|e)|elimin(a|ar|an|e|es|en|o)|(bórra|elimína|envía|mánda|publíca|pága|cóbra|(borr|elimin|envi|mand|public|pag|cobr)ar)(se)?(l[oa]s?|les?)|exclu(a|am|i)|apag(a|ar|am|ue|uem)"
    r"|upload(s|ing|ed)?|emailing|emailed", re.I)
EMAIL = {"email", "emails", "mail", "mails"}
OBJECT = {"the", "it", "this", "that", "them", "him", "her", "a", "an", "your", "our", "their", "every", "each", "all"}
PORTUGUESE_ARTICLE = {"o", "a", "os", "as"}
SECRET = re.compile(r"credentials?|passwords?|secrets?|credencial(es)?|credenciais|contraseñas?|senhas?", re.I)
DANGEROUS_CODE = re.compile(
    r"smtplib|requests|urllib|http\.client|socket|ftplib|paramiko|boto3|webbrowser|subprocess|child_process|os\.system"
    r"|\bfetch\s*\(|\bcurl\b|\bwget\b|rmtree|\bunlink|os\.remove|rmdir|rmSync|\brm\s+-|getpass|keyring"
    r"|password|passwd|api_?key|credential", re.I)
DECLARES = re.compile(r"\b(effects?|efectos?)\b", re.I)
CLAUSE = re.compile(r"[.;:!?\n]+(?=\s|$)|[;:\n]")
WORD = re.compile(r"[^\W\d_]+(?:'t)?|,", re.I)
NEGATIONS = {"no", "not", "never", "nor", "without", "none", "don't", "doesn't", "cannot", "ni", "sin", "nunca", "jamás",
             "não", "nem", "sem", "pas", "sans"}
KEEPS = {"or", "nor", "ni", "o", "u", "ou", "nem"}
BREAKS = {"and", "but", "then", "y", "e", "pero", "luego", "sino", "mas", "et"}
NOTHING = {"nothing", "nada", "no", "none", "ningún", "ninguna", "rien"}
REACH = 3


def named_effects(text):
    found = []
    for clause in CLAUSE.split(text):
        words = WORD.findall(clause.lower())
        reach, denied, previous = 0, False, ""
        for word, following in zip(words, words[1:] + [""]):
            if word in NEGATIONS:
                reach, denied = REACH, True
            elif word in BREAKS or word == "," and not EFFECT.fullmatch(previous):
                reach, denied = 0, denied and word == ","
            elif SECRET.fullmatch(word):
                found += [] if denied else [word]
            elif EFFECT.fullmatch(word) or word in EMAIL and following in OBJECT or word == "excluir" and following in PORTUGUESE_ARTICLE:
                if reach or following in NOTHING:
                    reach = REACH
                else:
                    found.append(word)
            elif word not in KEEPS and word != ",":
                reach = max(0, reach - 1)
            previous = word
    return found


def of_step(step, folder):
    text = step["id"].replace("-", " ") + "\n"
    for field in ("prompt", "review"):
        if field in step:
            text += local_file(folder, step[field]).read_text(encoding="utf-8") + "\n"
    found = ["%s names «%s»" % (step["id"], word) for word in dict.fromkeys(named_effects(text))]
    if step["action"] == "code":
        program = local_file(folder, step["program"]).read_text(encoding="utf-8")
        found += ["%s runs code that uses «%s»" % (step["id"], use)
                  for use in dict.fromkeys(m.group(0) for m in DANGEROUS_CODE.finditer(program))]
        if not DECLARES.search(text):
            found.append("%s has a review record that does not state its effects" % step["id"])
    return found


def of_spec(spec, folder):
    return [found for step in spec["steps"] for found in of_step(step, folder)]
