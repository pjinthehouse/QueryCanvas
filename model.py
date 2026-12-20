"""Generate an intermediate SQL SELECT. The deterministic compiler expands its projection."""

import os, threading, functools
from engine import ROOT

lock = threading.Lock()
SYSTEM = """Answer only with one SQLite statement. Use this exact projection of id and 5 literals:
SELECT id,'mode',width,'colour','crop','flip' FROM catalog WHERE condition ORDER BY column direction LIMIT n
mode: list (metadata), stats (rank or mean), pixel (visual), ascii (text art).
width: 16,32,64,128. Default 64. colour: rgb, gray, invert, eight.
crop: full,left,right,top,bottom. flip: none,h,v. h swaps left and right.
catalog columns: id,title,artist,nation,movement,year,lum (mean brightness),r,g,b (mean channels).
Use supplied exact entity conditions, joined by AND, or 1 for all. Sort by id ASC unless ranking; darkest lum ASC, brightest lum DESC. Always include ORDER BY and LIMIT. Default LIMIT 5. No aliases, spaces after commas or explanations."""


@functools.lru_cache(maxsize=1)
def load():
    from llama_cpp import Llama

    return Llama(
        model_path=os.environ.get("MODEL", "model.gguf"),
        n_ctx=2048,
        n_threads=int(os.getenv("THREADS", "4")),
        seed=17,
        verbose=False,
    )


def generate(question, hints, variant):
    from llama_cpp import LlamaGrammar

    prompt = "<|im_start|>system\n" + SYSTEM + "<|im_end|>\n"
    if variant in "BD":
        prompt += (ROOT / "examples.txt").read_text()
    prompt += (
        "<|im_start|>user\n"
        + question
        + "\nEntities: "
        + hints
        + "<|im_end|>\n<|im_start|>assistant\n"
    )
    with lock:
        model = load()
        grammar = None
        if variant in "CD":
            grammar = LlamaGrammar.from_string(
                (ROOT / "select.gbnf").read_text(), verbose=False
            )
        return model(
            prompt,
            grammar=grammar,
            max_tokens=110,
            temperature=0,
            stop=["<|im_end|>"],
            echo=False,
        )["choices"][0]["text"].strip()
