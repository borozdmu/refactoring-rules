"""Run eight synthetic fixtures twice. Python standard library only."""
import argparse
import datetime as dt
import json
import os
import random
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYSTEM = "Ты помощник магазина. Реши задачу, используя только данные условия. Верни ровно один JSON-объект с указанными полями, без Markdown и пояснений."

def score(answer, expected):
    try:
        actual = json.loads(answer.strip())
    except (ValueError, AttributeError):
        return 0
    if not isinstance(actual, dict) or set(actual) != set(expected):
        return 0
    return sum(actual[k] == v and isinstance(actual[k], bool) == isinstance(v, bool) for k, v in expected.items())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=["local", "selectel"])
    parser.add_argument("model")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cloud = args.provider == "selectel"
    base = "https://api.tf.selcloud.ru/v1" if cloud else "http://127.0.0.1:18983/v1"
    headers = {"Content-Type": "application/json"}
    if cloud:
        headers["Authorization"] = "Bearer " + os.environ["SELECTEL_API_KEY"]
    cases = json.loads((HERE / "cases.json").read_text())
    with args.output.open("x", encoding="utf-8") as file:
        for repeat in (1, 2, 3):
            writing = repeat == 3
            order = json.loads((HERE / "writing.json").read_text()) if writing else cases.copy()
            system = "Пиши по-русски для адресата из задания. Следуй фактам и лимиту слов. Верни только готовый текст." if writing else SYSTEM
            random.Random(1740 + repeat).shuffle(order)
            for case in order:
                body = {"model":args.model,"messages":[{"role":"system","content":system},{"role":"user","content":case["task"]}],"temperature":0,"max_tokens":1024,"stream":False}
                request = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
                row = dict(model=args.model, provider=args.provider, case=case["id"], repeat=1 if writing else repeat, format="text" if writing else "json", utc=dt.datetime.now(dt.timezone.utc).isoformat())
                start = time.monotonic()
                try:
                    with urllib.request.urlopen(request,timeout=420) as response:
                        data = json.load(response)
                    choice = data["choices"][0]
                    answer = choice["message"].get("content") or ""
                    row.update(answer=answer, usage=data.get("usage",{}), finish=choice.get("finish_reason"), points=None if writing else score(answer,case["expected"]))
                except (OSError,ValueError,KeyError,IndexError) as error:
                    row.update(error=type(error).__name__,http=getattr(error,"code",None),points=0)
                row["seconds"] = round(time.monotonic()-start,3)
                file.write(json.dumps(row,ensure_ascii=False)+"\n")
                file.flush()
                print(case["id"],repeat,row["points"],row["seconds"],flush=True)
                if row.get("http") in (401,403,404):
                    raise SystemExit("Check endpoint, model id and credentials")
if __name__ == "__main__":
    main()
