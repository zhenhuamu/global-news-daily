"""Translate English display text locally using a pinned Argos en→zh model."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from collections import defaultdict
from pathlib import Path
import re
from urllib.request import urlopen
from zipfile import ZipFile

from .social import CHINA, ROOT

MODEL_URLS = (
    "https://data.argosopentech.com/argospm/v1/translate-en_zh-1_9.argosmodel",
    "https://huggingface.co/TiberiuCristianLeon/Argostranslate/resolve/"
    "52632ee42da594912409d9a2ccc601984385de4d/translate-en_zh-1_9.argosmodel",
)
MODEL_SHA = "433e7c4f034d87fbe2353161e05f18646d7999452f801a4e1f0378522b9850ab"
MODEL_PACK = "translate-en_zh-1_9"
MODEL_FILES = ("sentencepiece.model", "model/config.json",
               "model/model.bin", "model/shared_vocabulary.json")
EN_WORDS = set("a an the of in on for is are was were he she they has have as and but at by from with it this that its will to we our their you after first latest new research says said us".split())
CJK = re.compile(r"[\u3400-\u9fff]")
PREPROCESS = re.compile(r"\s+")


def english_text(text, language=None):
    if not text or CJK.search(text):
        return False
    language = (language or "").lower().split("-", 1)[0]
    if language and language not in ("en", "und"):
        return False
    if language == "en":
        return True
    tokens = re.findall(r"[a-z]+", text.lower())
    if not tokens:
        return False
    return len(tokens) >= 4 and sum(word in EN_WORDS for word in tokens) >= 1 and all(
        c.isascii() or not c.isalpha() for c in text
    )


def apply_translations(posts, news, translate):
    pending = defaultdict(list)
    for items, keys, hint in [(posts, ("excerpt",), "language"),
                              (news, ("title", "summary"), None)]:
        for item in items:
            for key in keys:
                value = item.get(key)
                dst = key+"_zh"
                if not item.get(dst) and english_text(value, item.get(hint) if hint else None):
                    pending[value].append((item, dst))
    if not pending:
        return 0
    result = translate(list(pending))
    if len(result) != len(pending):
        raise ValueError("Translation count mismatch")
    written = 0
    for (source, refs), translated in zip(pending.items(), result):
        translated = PREPROCESS.sub(" ", translated.replace("▁", " ")).strip()
        if re.search(r"\bmultiple myeloma\b", source, re.I):
            translated = translated.replace("多发性肌瘤", "多发性骨髓瘤").replace("多发性脊髓瘤", "多发性骨髓瘤")
        if re.search(r"\bopen[- ]source\b", source, re.I):
            translated = translated.replace("开放源代码", "开源").replace("开放源头", "开源")
        if re.search(r"\bcryptocurrenc(?:y|ies)\b|\bcrypto\b", source, re.I) and not re.search(r"crypto\b.*\b(?:algorithm|library)", source, re.I):
            translated = translated.replace("密码、", "加密货币、")
        if "PeerTube" in source:
            translated = translated.replace("PereTube", "PeerTube")
        if source.endswith("…"):
            translated = translated.rstrip("…。.!")+"…"
        if source.startswith("…"):
            translated = "…"+translated.lstrip("…。.")
        if not CJK.search(translated):
            continue
        for item, key in refs:
            item[key] = translated
            written += 1
    return written


def archive_path(directory):
    directory.mkdir(parents=True, exist_ok=True)
    model = directory/"en_zh.argosmodel"
    if model.is_file() and sha256(model.read_bytes()).hexdigest() == MODEL_SHA:
        return model
    for url in MODEL_URLS:
        try:
            with urlopen(url, timeout=22) as response:
                payload = response.read(90_000_000)
        except OSError as exc:
            print(f"Translation download failed on {url.split('/')[2]}: {exc}")
            continue
        if sha256(payload).hexdigest() != MODEL_SHA:
            print(f"Translation model checksum mismatch on {url.split('/')[2]}")
            continue
        temporary = model.with_suffix(".download")
        temporary.write_bytes(payload)
        temporary.replace(model)
        return model
    raise RuntimeError("No validated translation model download was available")


def engine(directory):
    import ctranslate2
    import sentencepiece

    path = archive_path(directory)
    # Use only the specific checked model files; never unpack arbitrary archive paths.
    with ZipFile(path) as archive:
        for name in MODEL_FILES:
            member = f"{MODEL_PACK}/{name}"
            archive.extract(member, directory)
    base = directory/MODEL_PACK
    sp = sentencepiece.SentencePieceProcessor(model_file=str(base/"sentencepiece.model"))
    model = ctranslate2.Translator(str(base/"model"), device="cpu", intra_threads=2)

    def translate(texts):
        encoded = sp.encode(texts, out_type=str)
        result = model.translate_batch(encoded, beam_size=4, max_batch_size=12, max_decoding_length=200)
        return [sp.decode(r.hypotheses[0]) for r in result]

    return translate


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def write_json(path, data):
    temp=path.with_suffix(".json.tmp")
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--data-dir", type=Path, default=ROOT/"data")
    cli.add_argument("--model-dir", type=Path, required=True)
    cli.add_argument("--verify-model", action="store_true", help="Smoke-test uncached model acquisition")
    cli.add_argument("--date", default=datetime.now(CHINA).date().isoformat())
    args = cli.parse_args()
    selected = datetime.strptime(args.date, "%Y-%m-%d").date().isoformat()
    daily=args.data_dir/f"{selected}.json"
    social=args.data_dir/"social"/f"{selected}.json"
    xfile=args.data_dir/"x-editorial"/f"{selected}.json"
    edition, digest, xdata=read_json(daily), read_json(social), read_json(xfile)
    if args.verify_model:
        translate = engine(args.model_dir)
        sample = translate(["The central bank kept interest rates unchanged."])[0]
        if not CJK.search(sample):
            raise RuntimeError("English→Chinese model smoke test did not return Chinese")
        print("English→Chinese model download and inference verified")
    else:
        # On scheduled runs the model loads only when there is missing English text.
        translate = lambda batch: engine(args.model_dir)(batch)
    count = apply_translations(digest.get("posts", []) + xdata.get("posts", []), edition.get("items", []), translate)
    if count:
        if edition:
            write_json(daily, edition)
        if digest:
            write_json(social, digest)
        if xdata:
            write_json(xfile, xdata)
    print(f"Chinese translations for {selected}: {count} fields")
