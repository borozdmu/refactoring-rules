"""Повтор только пустых письменных ответов с лимитом 4096 вместо 1024."""
import json
import os
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
prompts = {t["id"]: t["task"] for t in json.loads((HERE / "writing.json").read_text())}
rows = [json.loads(line) for path in sorted((HERE / "results").glob("sel-*.jsonl"))
        for line in path.read_text().splitlines()]
with (HERE / "sensitivity.jsonl").open("x") as output:
    for row in rows:
        if row.get("format") != "text" or row.get("finish") != "length" or row.get("answer","").strip():
            continue
        data = {"model":row["model"],"messages":[{"role":"system","content":"Пиши по-русски для адресата из задания. Следуй фактам и лимиту слов. Верни только готовый текст."},{"role":"user","content":prompts[row["case"]]}],"temperature":0,"max_tokens":4096,"stream":False}
        req = urllib.request.Request("https://api.tf.selcloud.ru/v1/chat/completions",data=json.dumps(data).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+os.environ["SELECTEL_API_KEY"]})
        start=time.monotonic()
        result={"model":row["model"],"provider":"selectel","case":row["case"],"max_tokens":4096}
        try:
            with urllib.request.urlopen(req,timeout=420) as response:
                obj=json.load(response)
            choice=obj["choices"][0]
            result.update(answer=choice["message"].get("content") or "",finish=choice["finish_reason"],usage=obj.get("usage",{}))
        except OSError as err:
            result.update(error=type(err).__name__,http=getattr(err,"code",None))
        result["seconds"]=round(time.monotonic()-start,3)
        output.write(json.dumps(result,ensure_ascii=False)+"\n")
        output.flush()
        print(result["model"],result["case"],result.get("finish"),result["seconds"],flush=True)
